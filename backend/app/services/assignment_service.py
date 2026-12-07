"""Напівавтоматичне призначення кур'єра.

Диспетчер бачить рейтинг кандидатів із поясненнями «чому саме він» і
підтверджує вибір одним кліком. Автопризначення бере першого придатного.

Бали складаються з простих, зрозумілих правил (максимум 100):
    збіг зони роботи з адресою        до 30
    вільний денний ліміт              до 25
    близькість до місця забору        до 25
    транспорт під тип доставки        до 10
    кур'єр без активних замовлень      10 (нейтральний бонус за простій)
Кур'єр непридатний, якщо ліміт вичерпано або транспорт не підходить за вагою.
"""

from __future__ import annotations

from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.enums import (
    COURIER_ACTIVE_STATUSES,
    DeliveryType,
    OrderStatus,
    PackageSize,
    UserRole,
    VehicleType,
)
from app.core.errors import BusinessRuleError, NotFoundError, PermissionDeniedError
from app.models.order import Order
from app.models.user import User
from app.repositories.order_repository import OrderRepository
from app.schemas.assignment import AutoAssignAllResult, CourierSuggestion
from app.schemas.user import UserShort
from app.services.geo import haversine_km

STAFF_ROLES = frozenset({UserRole.ADMIN, UserRole.DISPATCHER})

#: Максимальна вага (кг), яку реально везти цим транспортом.
VEHICLE_MAX_WEIGHT_KG: dict[VehicleType, Decimal] = {
    VehicleType.ON_FOOT: Decimal("10"),
    VehicleType.BIKE: Decimal("15"),
    VehicleType.MOPED: Decimal("30"),
    VehicleType.CAR: Decimal("1000"),
}

VEHICLE_LABELS: dict[VehicleType, str] = {
    VehicleType.ON_FOOT: "пішки",
    VehicleType.BIKE: "велосипед",
    VehicleType.MOPED: "мопед",
    VehicleType.CAR: "авто",
}

#: Великі відправлення не возимо пішки чи на велосипеді.
LARGE_FORBIDDEN: frozenset[VehicleType] = frozenset({VehicleType.ON_FOOT, VehicleType.BIKE})

FAST_VEHICLES: frozenset[VehicleType] = frozenset(
    {VehicleType.BIKE, VehicleType.MOPED, VehicleType.CAR}
)

PROXIMITY_RADIUS_KM = 10.0


def _zone_tokens(zone: str) -> list[str]:
    cleaned = zone.replace(",", " ").replace(";", " ").replace(".", " ")
    return [token for token in cleaned.casefold().split() if len(token) >= 3]


class AssignmentService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.orders = OrderRepository(session)

    # ------------------------------------------------------------------

    def _couriers(self) -> list[User]:
        stmt = (
            select(User)
            .options(joinedload(User.courier_profile))
            .where(User.role == UserRole.COURIER, User.is_active.is_(True))
            .order_by(User.id)
        )
        return list(self.session.execute(stmt).unique().scalars().all())

    def _active_orders_by_courier(self) -> dict[int, list[Order]]:
        stmt = select(Order).where(
            Order.courier_id.is_not(None), Order.status.in_(list(COURIER_ACTIVE_STATUSES))
        )
        result: dict[int, list[Order]] = {}
        for order in self.session.execute(stmt).scalars().all():
            result.setdefault(order.courier_id, []).append(order)  # type: ignore[arg-type]
        return result

    @staticmethod
    def _score(
        order: Order, courier: User, active: list[Order]
    ) -> CourierSuggestion:
        profile = courier.courier_profile
        vehicle = profile.vehicle_type if profile else None
        zone = profile.work_zone if profile else ""
        limit = profile.max_daily_orders if profile else 20

        reasons: list[str] = []
        eligible = True
        score = 0

        # Денний ліміт
        load = len(active)
        if load >= limit:
            eligible = False
            reasons.append(f"Ліміт вичерпано ({load} із {limit})")
        else:
            score += round(25 * (1 - load / limit))
            reasons.append(f"Вільно слотів: {limit - load} із {limit}")

        # Транспорт
        if vehicle is not None:
            max_weight = VEHICLE_MAX_WEIGHT_KG[vehicle]
            if Decimal(order.package_weight) > max_weight:
                eligible = False
                reasons.append(
                    f"Не підходить за вагою: {order.package_weight} кг, транспорт "
                    f"({VEHICLE_LABELS[vehicle]}) до {max_weight} кг"
                )
            elif order.package_size == PackageSize.LARGE and vehicle in LARGE_FORBIDDEN:
                eligible = False
                reasons.append(f"Велике відправлення не везуть {VEHICLE_LABELS[vehicle]}")
            elif order.delivery_type == DeliveryType.EXPRESS and vehicle in FAST_VEHICLES:
                score += 10
                reasons.append(
                    f"Швидкий транспорт для експрес-доставки ({VEHICLE_LABELS[vehicle]})"
                )
            elif order.delivery_type == DeliveryType.STANDARD:
                score += 5
        else:
            reasons.append("Профіль кур'єра не заповнено")

        # Зона роботи
        addresses = f"{order.pickup_address} {order.delivery_address}".casefold()
        matched = [token for token in _zone_tokens(zone) if token in addresses]
        if matched:
            score += 30
            reasons.append(f"Працює в зоні: {zone}")
        elif zone:
            reasons.append(f"Зона «{zone}» не збігається з адресами")

        # Близькість до місця забору
        distance: float | None = None
        if order.pickup_lat is not None and order.pickup_lng is not None:
            points = [
                (o.delivery_lat if o.status != OrderStatus.COURIER_ASSIGNED else o.pickup_lat,
                 o.delivery_lng if o.status != OrderStatus.COURIER_ASSIGNED else o.pickup_lng)
                for o in active
            ]
            distances = [
                haversine_km(order.pickup_lat, order.pickup_lng, lat, lng)
                for lat, lng in points
                if lat is not None and lng is not None
            ]
            if distances:
                distance = round(min(distances), 1)
                score += round(25 * max(0.0, 1 - distance / PROXIMITY_RADIUS_KM))
                reasons.append(f"Найближча точка маршруту за {distance} км від забору")
        if not active:
            score += 10
            reasons.append("Зараз вільний")

        return CourierSuggestion(
            courier=UserShort.model_validate(courier),
            score=max(0, min(100, score)),
            eligible=eligible,
            active_orders=load,
            max_daily_orders=limit,
            vehicle_type=vehicle,
            work_zone=zone,
            distance_to_pickup_km=distance,
            reasons=reasons,
        )

    # ------------------------------------------------------------------

    def _load_waiting_order(self, order_id: int) -> Order:
        order = self.orders.get_by_id(order_id)
        if order is None:
            raise NotFoundError("Замовлення не знайдено", code="ORDER_NOT_FOUND")
        return order

    def suggestions(self, order_id: int, *, user: User) -> list[CourierSuggestion]:
        if user.role not in STAFF_ROLES:
            raise PermissionDeniedError("Підказки доступні лише диспетчеру й адміністратору")
        order = self._load_waiting_order(order_id)
        active_by_courier = self._active_orders_by_courier()
        result = [
            self._score(order, courier, active_by_courier.get(courier.id, []))
            for courier in self._couriers()
        ]
        result.sort(key=lambda item: (not item.eligible, -item.score, item.courier.id))
        return result

    def best_courier_id(self, order_id: int, *, user: User) -> int:
        for suggestion in self.suggestions(order_id, user=user):
            if suggestion.eligible:
                return suggestion.courier.id
        raise BusinessRuleError(
            "Немає придатного кур'єра: усі зайняті або транспорт не підходить",
            code="NO_ELIGIBLE_COURIER",
        )

    def waiting_order_ids(self) -> list[int]:
        """Черга на призначення: спочатку експрес, потім за часом створення."""
        stmt = (
            select(Order.id)
            .where(Order.status == OrderStatus.WAITING_FOR_COURIER)
            .order_by((Order.delivery_type == DeliveryType.EXPRESS).desc(), Order.created_at.asc())
        )
        return list(self.session.execute(stmt).scalars().all())

    @staticmethod
    def summarize(assigned: int, details: list[str]) -> AutoAssignAllResult:
        return AutoAssignAllResult(
            assigned=assigned, skipped=len(details), details=details
        )
