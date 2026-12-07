"""Бізнес-логіка замовлень: створення, доступ, редагування, статуси."""

from __future__ import annotations

from datetime import UTC, date, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.enums import (
    COURIER_SETTABLE_STATUSES,
    CUSTOMER_EDITABLE_STATUSES,
    DeliveryType,
    InvoiceStatus,
    OrderStatus,
    UserRole,
)
from app.core.errors import (
    BusinessRuleError,
    NotFoundError,
    PermissionDeniedError,
    ValidationError,
)
from app.core.pagination import Page, PageParams, SortParams
from app.models.delivery_proof import DeliveryProof
from app.models.order import Order
from app.models.order_status_history import OrderStatusHistory
from app.models.user import User
from app.repositories.history_repository import HistoryRepository
from app.repositories.order_repository import OrderRepository
from app.repositories.user_repository import UserRepository
from app.schemas.assignment import AutoAssignAllResult
from app.schemas.order import (
    OrderCancel,
    OrderCreate,
    OrderStatusChange,
    OrderUpdate,
    RouteStop,
)
from app.schemas.proof import DeliveryProofCreate
from app.services import status_rules
from app.services.assignment_service import AssignmentService
from app.services.geo import haversine_km, nearest_neighbor_order
from app.services.geocoding import geocode_address
from app.services.invoice_service import InvoiceService
from app.services.notification_service import NotificationService
from app.services.routing import RoadRoute, road_route
from app.services.tariff_service import TariffService
from app.services.tracking import generate_tracking_number

#: Поля, зміна яких перераховує вартість.
PRICE_FIELDS = frozenset(
    {"package_weight", "package_size", "delivery_type", "pickup_address", "delivery_address"}
)

#: Ролі, що бачать усі замовлення.
ORDER_READ_ALL_ROLES: frozenset[UserRole] = frozenset({UserRole.ADMIN, UserRole.DISPATCHER})

#: Ролі, що можуть призначати кур'єра на замовлення.
ASSIGN_COURIER_ROLES: frozenset[UserRole] = frozenset({UserRole.ADMIN, UserRole.DISPATCHER})

#: Ролі, що можуть створювати й редагувати замовлення.
ORDER_WRITE_ROLES: frozenset[UserRole] = frozenset(
    {UserRole.ADMIN, UserRole.DISPATCHER, UserRole.CUSTOMER}
)

#: Ролі, що можуть створювати замовлення від імені іншого клієнта.
ORDER_CREATE_FOR_OTHERS_ROLES: frozenset[UserRole] = frozenset(
    {UserRole.ADMIN, UserRole.DISPATCHER}
)


class OrderService:
    """Операції над замовленнями з перевіркою прав на backend."""

    def __init__(self, session: Session) -> None:
        self.session = session
        self.orders = OrderRepository(session)
        self.users = UserRepository(session)
        self.history = HistoryRepository(session)

    # ------------------------------------------------------------------
    # Права доступу
    # ------------------------------------------------------------------

    @staticmethod
    def scope_for(user: User) -> str:
        """Який обсяг замовлень бачить роль: all, own, assigned або none."""
        if user.role in ORDER_READ_ALL_ROLES:
            return "all"
        if user.role == UserRole.CUSTOMER:
            return "own"
        if user.role == UserRole.COURIER:
            return "assigned"
        return "none"

    @staticmethod
    def _ensure_can_read(order: Order, user: User) -> None:
        if user.role in ORDER_READ_ALL_ROLES:
            return
        if user.role == UserRole.CUSTOMER and order.customer_id == user.id:
            return
        if user.role == UserRole.COURIER and order.courier_id == user.id:
            return
        raise PermissionDeniedError("Ви можете переглядати лише власні замовлення")

    @staticmethod
    def _ensure_can_modify(order: Order, user: User) -> None:
        """Перевіряє право редагувати або скасовувати конкретне замовлення."""
        if user.role in {UserRole.ADMIN, UserRole.DISPATCHER}:
            return
        if user.role != UserRole.CUSTOMER or order.customer_id != user.id:
            raise PermissionDeniedError("Ви можете змінювати лише власні замовлення")
        if order.status not in CUSTOMER_EDITABLE_STATUSES:
            raise BusinessRuleError(
                "Замовлення вже не можна змінити: воно скасоване або передане кур'єру"
            )

    # ------------------------------------------------------------------
    # Читання
    # ------------------------------------------------------------------

    def list_orders(
        self,
        *,
        user: User,
        page: PageParams,
        sort: SortParams,
        search: str | None = None,
        status: OrderStatus | None = None,
        delivery_type: DeliveryType | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
        customer_id: int | None = None,
    ) -> Page[Order]:
        scope = self.scope_for(user)
        if scope == "none":
            return Page(items=[], total=0, page=page.page, page_size=page.page_size)
        courier_id = None
        if scope == "own":
            # Клієнт завжди бачить лише свої замовлення, хай там що в query.
            customer_id = user.id
        elif scope == "assigned":
            # Кур'єр бачить лише призначені йому замовлення.
            customer_id = None
            courier_id = user.id

        return self.orders.list_orders(
            page=page,
            sort=sort,
            search=search,
            status=status,
            delivery_type=delivery_type,
            date_from=date_from,
            date_to=date_to,
            customer_id=customer_id,
            courier_id=courier_id,
        )

    def get_order(self, order_id: int, *, user: User) -> Order:
        order = self.orders.get_by_id(order_id)
        if order is None:
            raise NotFoundError("Замовлення не знайдено", code="ORDER_NOT_FOUND")
        self._ensure_can_read(order, user)
        return order

    def get_history(self, order_id: int, *, user: User) -> list[OrderStatusHistory]:
        order = self.get_order(order_id, user=user)
        return self.history.list_for_order(order.id)

    # ------------------------------------------------------------------
    # Запис
    # ------------------------------------------------------------------

    @staticmethod
    def _geocode(address: str) -> tuple[float | None, float | None]:
        """Геокодує адресу; при вимкненому геокодуванні чи помилці - (None, None)."""
        from app.core.config import settings

        if not settings.geocoding_enabled:
            return None, None
        coords = geocode_address(address)
        return coords if coords is not None else (None, None)

    def _backfill_coordinates(self, orders: list[Order], *, limit: int = 8) -> None:
        """Дозаповнює координати замовлень, яким їх не вдалося визначити раніше.

        Неоплачений рахунок перераховується: відстань тепер відома, а не умовні 5 км.
        """
        from app.core.config import settings

        if not settings.geocoding_enabled:
            return
        changed = False
        for order in [o for o in orders if o.pickup_lat is None or o.delivery_lat is None][:limit]:
            if order.pickup_lat is None:
                order.pickup_lat, order.pickup_lng = self._geocode(order.pickup_address)
            if order.delivery_lat is None:
                order.delivery_lat, order.delivery_lng = self._geocode(order.delivery_address)
            if order.pickup_lat is not None and order.delivery_lat is not None:
                paid = order.invoice is not None and order.invoice.status == InvoiceStatus.PAID
                if not paid:
                    TariffService(self.session).price_order(order)
                    InvoiceService(self.session).refresh_amount(order)
            changed = True
        if changed:
            self.orders.commit()

    def create_order(self, payload: OrderCreate, *, user: User) -> Order:
        if user.role not in ORDER_WRITE_ROLES:
            raise PermissionDeniedError("Ця роль не може створювати замовлення")

        customer_id = self._resolve_customer_id(payload.customer_id, user)
        pickup_lat, pickup_lng = self._geocode(payload.pickup_address)
        delivery_lat, delivery_lng = self._geocode(payload.delivery_address)

        order = Order(
            tracking_number=generate_tracking_number(self.session),
            customer_id=customer_id,
            sender_name=payload.sender_name,
            sender_phone=payload.sender_phone,
            pickup_address=payload.pickup_address,
            pickup_lat=pickup_lat,
            pickup_lng=pickup_lng,
            recipient_name=payload.recipient_name,
            recipient_phone=payload.recipient_phone,
            delivery_address=payload.delivery_address,
            delivery_lat=delivery_lat,
            delivery_lng=delivery_lng,
            package_description=payload.package_description,
            package_weight=payload.package_weight,
            package_size=payload.package_size,
            delivery_type=payload.delivery_type,
            desired_delivery_date=payload.desired_delivery_date,
            comment=payload.comment,
            status=OrderStatus.CREATED,
        )
        self.orders.add(order)

        # Тарифікація: вартість і рахунок з'являються разом із замовленням.
        TariffService(self.session).price_order(order)
        InvoiceService(self.session).issue_for_order(order)

        # Перший запис в історії: замовлення з'явилося в системі.
        self.history.record(
            order_id=order.id,
            previous_status=None,
            new_status=OrderStatus.CREATED,
            changed_by_user_id=user.id,
            comment="Замовлення створено",
        )
        NotificationService(self.session).order_created(order)
        self.orders.commit()
        self.session.refresh(order)
        return self.orders.get_by_id(order.id)  # type: ignore[return-value]

    def _resolve_customer_id(self, requested_customer_id: int | None, user: User) -> int:
        """Визначає, кому належатиме замовлення."""
        if user.role == UserRole.CUSTOMER:
            return user.id

        if requested_customer_id is None:
            raise ValidationError(
                "Вкажіть клієнта, від імені якого створюється замовлення",
                details=[{"field": "customer_id", "message": "Обов'язкове поле"}],
            )
        if user.role not in ORDER_CREATE_FOR_OTHERS_ROLES:
            raise PermissionDeniedError("Ця роль не може створювати замовлення для клієнтів")

        customer = self.users.get_by_id(requested_customer_id)
        if customer is None:
            raise NotFoundError("Клієнта не знайдено", code="CUSTOMER_NOT_FOUND")
        if customer.role != UserRole.CUSTOMER:
            raise ValidationError("Замовлення можна створити лише для користувача з роллю CUSTOMER")
        if not customer.is_active:
            raise BusinessRuleError("Обліковий запис клієнта заблоковано")
        return customer.id

    def update_order(self, order_id: int, payload: OrderUpdate, *, user: User) -> Order:
        order = self.orders.get_by_id(order_id)
        if order is None:
            raise NotFoundError("Замовлення не знайдено", code="ORDER_NOT_FOUND")
        self._ensure_can_modify(order, user)

        if order.status == OrderStatus.CANCELLED:
            raise BusinessRuleError("Скасоване замовлення не можна редагувати")

        changes = payload.changes()
        if not changes:
            return order

        for field, value in changes.items():
            if value is not None or field == "comment":
                setattr(order, field, value)

        # Адреси перевіряємо ще раз: у PATCH могла прийти лише одна з них.
        if order.pickup_address.strip().casefold() == order.delivery_address.strip().casefold():
            raise ValidationError("Адреса отримання та адреса доставки не повинні збігатися")

        if "pickup_address" in changes:
            order.pickup_lat, order.pickup_lng = self._geocode(order.pickup_address)
        if "delivery_address" in changes:
            order.delivery_lat, order.delivery_lng = self._geocode(order.delivery_address)

        # Після оплати вартість фіксується; до оплати - перераховується.
        invoice_service = InvoiceService(self.session)
        if PRICE_FIELDS & changes.keys() and not (
            order.invoice is not None and order.invoice.status == InvoiceStatus.PAID
        ):
            TariffService(self.session).price_order(order)
            invoice_service.refresh_amount(order)

        self.orders.commit()
        self.session.refresh(order)
        return self.orders.get_by_id(order.id)  # type: ignore[return-value]

    def change_status(
        self, order_id: int, payload: OrderStatusChange, *, user: User
    ) -> Order:
        """Зміна статусу: диспетчер/адмін - будь-який дозволений перехід,
        кур'єр - лише статуси доставки на власному замовленні."""
        order = self.orders.get_by_id(order_id)
        if order is None:
            raise NotFoundError("Замовлення не знайдено", code="ORDER_NOT_FOUND")

        if payload.status == OrderStatus.COURIER_ASSIGNED:
            raise BusinessRuleError(
                "Призначайте кур'єра через окремий ендпоінт /orders/{id}/assign-courier"
            )

        if user.role == UserRole.COURIER:
            if order.courier_id != user.id:
                raise PermissionDeniedError("Це замовлення призначено не вам")
            if payload.status == OrderStatus.DELIVERED:
                raise BusinessRuleError(
                    "Доставку підтверджують підписом або фото: використайте /orders/{id}/deliver",
                    code="PROOF_REQUIRED",
                )
            if payload.status not in COURIER_SETTABLE_STATUSES:
                raise PermissionDeniedError(
                    "Кур'єр може лише просувати доставку: забрано, у дорозі, доставлено "
                    "або невдала доставка"
                )
        else:
            status_rules.ensure_role_can_change_status(user.role)

        status_rules.ensure_transition_allowed(order.status, payload.status)

        return self._apply_status(order, payload.status, user=user, comment=payload.comment)

    def assign_courier(
        self, order_id: int, courier_id: int, *, user: User, auto: bool = False
    ) -> Order:
        """Диспетчер/адмін призначає кур'єра на замовлення, що очікує забору."""
        if user.role not in ASSIGN_COURIER_ROLES:
            raise PermissionDeniedError("Призначати кур'єра можуть лише диспетчер і адміністратор")

        order = self.orders.get_by_id(order_id)
        if order is None:
            raise NotFoundError("Замовлення не знайдено", code="ORDER_NOT_FOUND")

        status_rules.ensure_transition_allowed(order.status, OrderStatus.COURIER_ASSIGNED)

        courier = self.users.get_by_id(courier_id)
        if courier is None or courier.role != UserRole.COURIER:
            raise NotFoundError("Кур'єра не знайдено", code="COURIER_NOT_FOUND")
        if not courier.is_active:
            raise BusinessRuleError("Обліковий запис кур'єра заблоковано")

        order.courier = courier
        prefix = "Автопризначення" if auto else "Призначено кур'єра"
        return self._apply_status(
            order,
            OrderStatus.COURIER_ASSIGNED,
            user=user,
            comment=f"{prefix}: {courier.full_name}",
        )

    def auto_assign(self, order_id: int, *, user: User) -> Order:
        """Призначає найкращого придатного кур'єра за рейтингом."""
        courier_id = AssignmentService(self.session).best_courier_id(order_id, user=user)
        return self.assign_courier(order_id, courier_id, user=user, auto=True)

    def auto_assign_all(self, *, user: User) -> AutoAssignAllResult:
        """Розподіляє всю чергу «очікує кур'єра»; що не вдалося - лишається диспетчеру."""
        if user.role not in ASSIGN_COURIER_ROLES:
            raise PermissionDeniedError("Призначати кур'єра можуть лише диспетчер і адміністратор")
        assigned = 0
        notes: list[str] = []
        for order_id in AssignmentService(self.session).waiting_order_ids():
            try:
                self.auto_assign(order_id, user=user)
                assigned += 1
            except BusinessRuleError as error:
                order = self.orders.get_by_id(order_id)
                tracking = order.tracking_number if order else str(order_id)
                notes.append(f"{tracking}: {error.message}")
        return AssignmentService.summarize(assigned, notes)

    def deliver_with_proof(
        self, order_id: int, payload: DeliveryProofCreate, *, user: User
    ) -> Order:
        """Вручення з підписом одержувача та/або фото - єдиний шлях кур'єра до DELIVERED."""
        order = self.orders.get_by_id(order_id)
        if order is None:
            raise NotFoundError("Замовлення не знайдено", code="ORDER_NOT_FOUND")
        if user.role == UserRole.COURIER:
            if order.courier_id != user.id:
                raise PermissionDeniedError("Це замовлення призначено не вам")
        elif user.role not in ASSIGN_COURIER_ROLES:
            raise PermissionDeniedError("Підтвердити доставку може кур'єр або диспетчер")

        status_rules.ensure_transition_allowed(order.status, OrderStatus.DELIVERED)

        self.session.add(
            DeliveryProof(
                order_id=order.id,
                recipient_name=payload.recipient_name or order.recipient_name,
                signature_data=payload.signature_data,
                photo_data=payload.photo_data,
                note=payload.note,
                created_by_id=user.id,
            )
        )
        proofs = [
            label
            for label, value in (("підпис", payload.signature_data), ("фото", payload.photo_data))
            if value
        ]
        return self._apply_status(
            order,
            OrderStatus.DELIVERED,
            user=user,
            comment=f"Доставлено, підтвердження: {' і '.join(proofs)}",
        )

    def get_proof(self, order_id: int, *, user: User) -> DeliveryProof:
        order = self.get_order(order_id, user=user)
        proof = self.session.execute(
            select(DeliveryProof).where(DeliveryProof.order_id == order.id)
        ).scalar_one_or_none()
        if proof is None:
            raise NotFoundError(
                "Підтвердження доставки ще немає", code="PROOF_NOT_FOUND"
            )
        return proof

    def list_map_orders(self, *, user: User) -> list[Order]:
        """Активні замовлення з координатами - для карти ADMIN/DISPATCHER."""
        if user.role not in ORDER_READ_ALL_ROLES:
            raise PermissionDeniedError("Карта доступна лише ADMIN і DISPATCHER")
        orders = self.orders.list_active_with_coordinates()
        self._backfill_coordinates(orders)
        return [
            order
            for order in orders
            if order.pickup_lat is not None or order.delivery_lat is not None
        ]

    def build_route(self, *, user: User) -> tuple[list[RouteStop], float, RoadRoute | None]:
        """Маршрут кур'єра на сьогодні: найближчий сусід за координатами."""
        if user.role != UserRole.COURIER:
            raise PermissionDeniedError("Маршрут доступний лише кур'єру")

        orders = self.orders.list_active_for_courier(user.id)
        self._backfill_coordinates(orders)

        points: list[tuple[int, float, float]] = []
        stage_by_order: dict[int, str] = {}
        for order in orders:
            if order.status == OrderStatus.COURIER_ASSIGNED:
                stage, lat, lng = "pickup", order.pickup_lat, order.pickup_lng
            else:
                stage, lat, lng = "delivery", order.delivery_lat, order.delivery_lng
            if lat is None or lng is None:
                continue
            points.append((order.id, lat, lng))
            stage_by_order[order.id] = stage

        orders_by_id = {order.id: order for order in orders}
        ordered_ids = nearest_neighbor_order(points)
        coords_by_id = {point[0]: (point[1], point[2]) for point in points}

        stops: list[RouteStop] = []
        for order_id_ in ordered_ids:
            order = orders_by_id[order_id_]
            stage = stage_by_order[order_id_]
            lat, lng = coords_by_id[order_id_]
            address = order.pickup_address if stage == "pickup" else order.delivery_address
            stops.append(
                RouteStop(
                    order_id=order.id,
                    tracking_number=order.tracking_number,
                    stage=stage,
                    address=address,
                    recipient_name=order.recipient_name,
                    lat=lat,
                    lng=lng,
                    status=order.status,
                )
            )

        total_distance = 0.0
        for first, second in zip(stops, stops[1:], strict=False):
            total_distance += haversine_km(first.lat, first.lng, second.lat, second.lng)

        road = road_route([(stop.lat, stop.lng) for stop in stops])
        return stops, round(total_distance, 2), road

    def cancel_order(self, order_id: int, payload: OrderCancel, *, user: User) -> Order:
        """Скасування замовлення."""
        order = self.orders.get_by_id(order_id)
        if order is None:
            raise NotFoundError("Замовлення не знайдено", code="ORDER_NOT_FOUND")
        self._ensure_can_modify(order, user)

        if order.status == OrderStatus.CANCELLED:
            raise BusinessRuleError("Замовлення вже скасоване")
        if not status_rules.is_cancellable(order.status):
            raise BusinessRuleError("Це замовлення вже не можна скасувати")

        status_rules.ensure_transition_allowed(order.status, OrderStatus.CANCELLED)
        return self._apply_status(
            order,
            OrderStatus.CANCELLED,
            user=user,
            comment=payload.comment or "Замовлення скасовано",
        )

    def _apply_status(
        self,
        order: Order,
        new_status: OrderStatus,
        *,
        user: User,
        comment: str | None,
    ) -> Order:
        """Змінює статус і завжди пише запис в історію."""
        previous_status = order.status
        order.status = new_status
        if new_status == OrderStatus.CANCELLED:
            order.cancelled_at = datetime.now(UTC)
        if new_status == OrderStatus.WAITING_FOR_COURIER:
            # Повторна відправка в чергу (наприклад, після невдалої доставки) -
            # попередній кур'єр більше не прив'язаний до замовлення.
            order.courier_id = None

        self.history.record(
            order_id=order.id,
            previous_status=previous_status,
            new_status=new_status,
            changed_by_user_id=user.id,
            comment=comment,
        )
        if new_status == OrderStatus.CANCELLED:
            InvoiceService(self.session).on_order_cancelled(order)
        NotificationService(self.session).status_changed(order, new_status)
        self.orders.commit()
        self.session.refresh(order)
        return self.orders.get_by_id(order.id)  # type: ignore[return-value]
