"""Наповнення бази тестовими даними.

Запуск (з каталогу backend):

    python -m scripts.seed

Скрипт ідемпотентний: повторний запуск не створює дублікатів.
Паролі беруться зі змінної SEED_DEFAULT_PASSWORD і призначені лише для
локальної демонстрації.
"""

from __future__ import annotations

import base64
import random
import sys
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from pathlib import Path

# Дозволяє запускати скрипт напряму: python scripts/seed.py
sys.path.append(str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.core.config import settings  # noqa: E402
from app.core.enums import (  # noqa: E402
    DeliveryType,
    InvoiceStatus,
    OrderStatus,
    PackageSize,
    PaymentMethod,
    UserRole,
    VehicleType,
)
from app.core.security import hash_password  # noqa: E402
from app.database.session import SessionLocal  # noqa: E402
from app.models.courier_profile import CourierProfile  # noqa: E402
from app.models.delivery_proof import DeliveryProof  # noqa: E402
from app.models.order import Order  # noqa: E402
from app.models.order_status_history import OrderStatusHistory  # noqa: E402
from app.models.user import User  # noqa: E402
from app.services.invoice_service import InvoiceService  # noqa: E402
from app.services.notification_service import NotificationService  # noqa: E402
from app.services.tariff_service import TariffService  # noqa: E402
from app.services.tracking import generate_tracking_number  # noqa: E402

# Seed працює офлайн: відстані для тарифів рахуємо по прямій, без запитів до OSRM.
settings.routing_enabled = False

DEFAULT_PASSWORD = settings.seed_default_password

#: Тестові облікові записи. Ті самі дані описані в README.
SEED_USERS: list[dict[str, object]] = [
    {
        "first_name": "Оксана",
        "last_name": "Адміненко",
        "email": settings.seed_admin_email,
        "phone": "+380671000001",
        "role": UserRole.ADMIN,
    },
    {
        "first_name": "Дмитро",
        "last_name": "Диспетченко",
        "email": "dispatcher@courier.ua",
        "phone": "+380671000002",
        "role": UserRole.DISPATCHER,
    },
    {
        "first_name": "Ігор",
        "last_name": "Кур'єренко",
        "email": "courier@courier.ua",
        "phone": "+380671000004",
        "role": UserRole.COURIER,
    },
    {
        "first_name": "Марія",
        "last_name": "Веломоторенко",
        "email": "courier2@courier.ua",
        "phone": "+380671000007",
        "role": UserRole.COURIER,
    },
    {
        "first_name": "Олена",
        "last_name": "Клієнтенко",
        "email": "customer1@courier.ua",
        "phone": "+380671000005",
        "role": UserRole.CUSTOMER,
    },
    {
        "first_name": "Павло",
        "last_name": "Замовленко",
        "email": "customer2@courier.ua",
        "phone": "+380671000006",
        "role": UserRole.CUSTOMER,
    },
]

#: Координати (lat, lng) для адрес, що використовуються нижче - без мережевого
#: геокодування, щоб seed працював миттєво й офлайн.
COORDS: dict[str, tuple[float, float]] = {
    "м. Київ, вул. Хрещатик, 22, кв. 14": (50.4487, 30.5235),
    "м. Київ, вул. Січових Стрільців, 7, офіс 4": (50.4601, 30.5131),
    "м. Київ, пр. Науки, 12, під'їзд 2": (50.3833, 30.4833),
    "м. Київ, вул. Антоновича, 3, кв. 88": (50.4350, 30.5222),
    "м. Київ, вул. Велика Васильківська, 100": (50.4312, 30.5223),
    "м. Київ, вул. Саксаганського, 55": (50.4368, 30.5147),
    "м. Київ, бул. Лесі Українки, 26": (50.4280, 30.5423),
    "м. Київ, вул. Дегтярівська, 21": (50.4634, 30.4799),
    "м. Львів, вул. Городоцька, 100": (49.8397, 24.0048),
    "м. Львів, вул. Зелена, 45, кв. 9": (49.8419, 24.0547),
    "м. Львів, вул. Стрийська, 30, офіс 12": (49.8219, 24.0066),
}


_SIGNATURE_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="320" height="120" viewBox="0 0 320 120">'
    '<path d="M20 80 C40 20 60 20 70 70 S100 100 120 50 S160 30 170 80 S210 90 230 40 '
    'S270 30 300 70" fill="none" stroke="#1e293b" stroke-width="3" stroke-linecap="round"/>'
    "</svg>"
)
SIGNATURE_DATA = "data:image/svg+xml;base64," + base64.b64encode(_SIGNATURE_SVG.encode()).decode()


def _finalize_billing(session: Session, order: Order, *, paid_at: datetime | None = None) -> None:
    """Вартість, рахунок і (для доставлених) підтвердження вручення демонстраційного замовлення."""
    TariffService(session).price_order(order)
    session.flush()
    invoice = InvoiceService(session).issue_for_order(order)
    if invoice is None:
        return
    if order.status == OrderStatus.DELIVERED:
        moment = paid_at or datetime.now(UTC)
        # Більшість доставлених замовлень оплачено картою, частина - готівкою кур'єру.
        invoice.status = InvoiceStatus.PAID
        invoice.payment_method = (
            PaymentMethod.CARD if order.id % 4 else PaymentMethod.CASH
        )
        invoice.paid_at = moment
        invoice.transaction_id = f"TXN-DEMO{order.id:06d}"
        if invoice.payment_method == PaymentMethod.CARD:
            invoice.card_last4 = "4242"
        has_proof = session.execute(
            select(DeliveryProof.id).where(DeliveryProof.order_id == order.id)
        ).first()
        if has_proof is None:
            session.add(
                DeliveryProof(
                    order_id=order.id,
                    recipient_name=order.recipient_name,
                    signature_data=SIGNATURE_DATA,
                    note="Демонстраційне підтвердження",
                    created_by_id=order.courier_id,
                )
            )
    elif order.status == OrderStatus.CANCELLED:
        invoice.status = InvoiceStatus.CANCELLED
    session.flush()


def _get_or_create_user(session: Session, data: dict[str, object]) -> User:
    email = str(data["email"]).lower()
    existing = session.execute(select(User).where(User.email == email)).scalar_one_or_none()
    if existing is not None:
        return existing

    user = User(
        first_name=str(data["first_name"]),
        last_name=str(data["last_name"]),
        email=email,
        phone=str(data["phone"]),
        password_hash=hash_password(DEFAULT_PASSWORD),
        role=data["role"],  # type: ignore[arg-type]
        is_active=True,
    )
    session.add(user)
    session.flush()
    return user


def _create_order(
    session: Session,
    *,
    customer: User,
    author: User,
    sender_name: str,
    sender_phone: str,
    pickup_address: str,
    recipient_name: str,
    recipient_phone: str,
    delivery_address: str,
    package_description: str,
    package_weight: Decimal,
    package_size: PackageSize,
    delivery_type: DeliveryType,
    days_ahead: int,
    comment: str | None,
    transitions: list[tuple[OrderStatus, str]],
    courier: User | None = None,
    created_at: datetime | None = None,
    offsets_min: list[int] | None = None,
) -> Order:
    """Створює замовлення і проводить його через ланцюжок статусів.

    `created_at` і `offsets_min` (хвилини від створення до кожного переходу) дозволяють
    згенерувати «історичні» замовлення для аналітики.
    """
    pickup_lat, pickup_lng = COORDS.get(pickup_address, (None, None))
    delivery_lat, delivery_lng = COORDS.get(delivery_address, (None, None))

    order = Order(
        tracking_number=generate_tracking_number(session),
        customer_id=customer.id,
        sender_name=sender_name,
        sender_phone=sender_phone,
        pickup_address=pickup_address,
        pickup_lat=pickup_lat,
        pickup_lng=pickup_lng,
        recipient_name=recipient_name,
        recipient_phone=recipient_phone,
        delivery_address=delivery_address,
        delivery_lat=delivery_lat,
        delivery_lng=delivery_lng,
        package_description=package_description,
        package_weight=package_weight,
        package_size=package_size,
        delivery_type=delivery_type,
        desired_delivery_date=date.today() + timedelta(days=days_ahead),
        comment=comment,
        status=OrderStatus.CREATED,
    )
    if created_at is not None:
        order.created_at = created_at
        order.updated_at = created_at
    session.add(order)
    session.flush()

    session.add(
        OrderStatusHistory(
            order_id=order.id,
            previous_status=None,
            new_status=OrderStatus.CREATED,
            changed_by_user_id=customer.id,
            comment="Замовлення створено",
            **({"created_at": created_at} if created_at is not None else {}),
        )
    )

    current = OrderStatus.CREATED
    last_moment = created_at
    for index, (target_status, note) in enumerate(transitions):
        if target_status == OrderStatus.COURIER_ASSIGNED and courier is not None:
            order.courier_id = courier.id
        moment = (
            created_at + timedelta(minutes=offsets_min[index])
            if created_at is not None and offsets_min is not None
            else None
        )
        session.add(
            OrderStatusHistory(
                order_id=order.id,
                previous_status=current,
                new_status=target_status,
                changed_by_user_id=author.id,
                comment=note,
                **({"created_at": moment} if moment is not None else {}),
            )
        )
        current = target_status
        order.status = target_status
        last_moment = moment or last_moment
        if target_status == OrderStatus.CANCELLED:
            order.cancelled_at = moment or datetime.now(UTC)

    if last_moment is not None and created_at is not None:
        order.updated_at = last_moment
    session.flush()
    _finalize_billing(session, order, paid_at=last_moment)
    return order


def _create_courier_profile(
    session: Session,
    *,
    courier: User,
    vehicle_type: VehicleType,
    work_zone: str,
    shift_start: time,
    shift_end: time,
    max_daily_orders: int,
) -> None:
    existing = session.execute(
        select(CourierProfile).where(CourierProfile.user_id == courier.id)
    ).scalar_one_or_none()
    if existing is not None:
        return
    session.add(
        CourierProfile(
            user_id=courier.id,
            vehicle_type=vehicle_type,
            work_zone=work_zone,
            shift_start=shift_start,
            shift_end=shift_end,
            max_daily_orders=max_daily_orders,
        )
    )


def seed() -> None:
    """Створює користувачів і демонстраційні замовлення."""
    session: Session = SessionLocal()
    try:
        users = {str(data["email"]): _get_or_create_user(session, data) for data in SEED_USERS}
        session.commit()

        admin = users[settings.seed_admin_email.lower()]
        dispatcher = users["dispatcher@courier.ua"]
        courier_one = users["courier@courier.ua"]
        courier_two = users["courier2@courier.ua"]
        customer_one = users["customer1@courier.ua"]
        customer_two = users["customer2@courier.ua"]

        _create_courier_profile(
            session,
            courier=courier_one,
            vehicle_type=VehicleType.BIKE,
            work_zone="Київ, центр",
            shift_start=time(9, 0),
            shift_end=time(18, 0),
            max_daily_orders=15,
        )
        _create_courier_profile(
            session,
            courier=courier_two,
            vehicle_type=VehicleType.CAR,
            work_zone="Львів",
            shift_start=time(10, 0),
            shift_end=time(19, 0),
            max_daily_orders=25,
        )
        session.commit()

        existing_orders = session.execute(select(Order.id)).first()
        if existing_orders is not None:
            print("Замовлення вже є в базі - пропускаю створення демонстраційних замовлень.")
            _backfill_billing(session)
            _seed_history(session, users)
            session.commit()
            _print_credentials()
            return

        _create_order(
            session,
            customer=customer_one,
            author=customer_one,
            sender_name="Олена Клієнтенко",
            sender_phone="+380671000005",
            pickup_address="м. Київ, вул. Хрещатик, 22, кв. 14",
            recipient_name="Андрій Бондар",
            recipient_phone="+380931112233",
            delivery_address="м. Київ, вул. Січових Стрільців, 7, офіс 4",
            package_description="Документи в конверті A4",
            package_weight=Decimal("0.300"),
            package_size=PackageSize.SMALL,
            delivery_type=DeliveryType.EXPRESS,
            days_ahead=1,
            comment="Зателефонувати за 15 хвилин до приїзду",
            transitions=[],
        )

        _create_order(
            session,
            customer=customer_one,
            author=dispatcher,
            sender_name="Олена Клієнтенко",
            sender_phone="+380671000005",
            pickup_address="м. Київ, вул. Хрещатик, 22, кв. 14",
            recipient_name="Світлана Гриценко",
            recipient_phone="+380951234567",
            delivery_address="м. Київ, пр. Науки, 12, під'їзд 2",
            package_description="Коробка з книгами",
            package_weight=Decimal("4.500"),
            package_size=PackageSize.MEDIUM,
            delivery_type=DeliveryType.STANDARD,
            days_ahead=2,
            comment=None,
            transitions=[(OrderStatus.CONFIRMED, "Замовлення підтверджено диспетчером")],
        )

        _create_order(
            session,
            customer=customer_two,
            author=dispatcher,
            sender_name="Павло Замовленко",
            sender_phone="+380671000006",
            pickup_address="м. Львів, вул. Городоцька, 100",
            recipient_name="Тарас Левко",
            recipient_phone="+380677654321",
            delivery_address="м. Львів, вул. Зелена, 45, кв. 9",
            package_description="Запчастини для велосипеда",
            package_weight=Decimal("7.250"),
            package_size=PackageSize.LARGE,
            delivery_type=DeliveryType.STANDARD,
            days_ahead=3,
            comment="Крихке, не кидати",
            transitions=[
                (OrderStatus.CONFIRMED, "Замовлення підтверджено"),
                (OrderStatus.WAITING_FOR_COURIER, "Передано в очікування кур'єра"),
            ],
        )

        _create_order(
            session,
            customer=customer_two,
            author=admin,
            sender_name="Павло Замовленко",
            sender_phone="+380671000006",
            pickup_address="м. Львів, вул. Городоцька, 100",
            recipient_name="Ірина Мельник",
            recipient_phone="+380632223344",
            delivery_address="м. Львів, вул. Стрийська, 30, офіс 12",
            package_description="Подарунковий набір",
            package_weight=Decimal("1.100"),
            package_size=PackageSize.SMALL,
            delivery_type=DeliveryType.EXPRESS,
            days_ahead=1,
            comment=None,
            transitions=[(OrderStatus.CANCELLED, "Клієнт передумав")],
        )

        _create_order(
            session,
            customer=customer_one,
            author=customer_one,
            sender_name="Олена Клієнтенко",
            sender_phone="+380671000005",
            pickup_address="м. Київ, вул. Хрещатик, 22, кв. 14",
            recipient_name="Віктор Савчук",
            recipient_phone="+380504445566",
            delivery_address="м. Київ, вул. Антоновича, 3, кв. 88",
            package_description="Ноутбук у захисному кейсі",
            package_weight=Decimal("2.800"),
            package_size=PackageSize.MEDIUM,
            delivery_type=DeliveryType.EXPRESS,
            days_ahead=4,
            comment="Тільки особисто в руки одержувачу",
            transitions=[],
        )

        # --- Частина 2: повний цикл доставки з кур'єром ---

        _create_order(
            session,
            customer=customer_one,
            author=dispatcher,
            sender_name="Олена Клієнтенко",
            sender_phone="+380671000005",
            pickup_address="м. Київ, вул. Велика Васильківська, 100",
            recipient_name="Назар Кравець",
            recipient_phone="+380687778899",
            delivery_address="м. Київ, вул. Саксаганського, 55",
            package_description="Коробка з посудом",
            package_weight=Decimal("3.200"),
            package_size=PackageSize.MEDIUM,
            delivery_type=DeliveryType.STANDARD,
            days_ahead=1,
            comment=None,
            courier=courier_one,
            transitions=[
                (OrderStatus.CONFIRMED, "Замовлення підтверджено"),
                (OrderStatus.WAITING_FOR_COURIER, "Передано в очікування кур'єра"),
                (OrderStatus.COURIER_ASSIGNED, "Призначено кур'єра: Ігор Кур'єренко"),
            ],
        )

        _create_order(
            session,
            customer=customer_one,
            author=courier_one,
            sender_name="Олена Клієнтенко",
            sender_phone="+380671000005",
            pickup_address="м. Київ, бул. Лесі Українки, 26",
            recipient_name="Тетяна Шевчук",
            recipient_phone="+380509990011",
            delivery_address="м. Київ, вул. Дегтярівська, 21",
            package_description="Пакунок з одягом",
            package_weight=Decimal("1.700"),
            package_size=PackageSize.SMALL,
            delivery_type=DeliveryType.EXPRESS,
            days_ahead=0,
            comment=None,
            courier=courier_one,
            transitions=[
                (OrderStatus.CONFIRMED, "Замовлення підтверджено"),
                (OrderStatus.WAITING_FOR_COURIER, "Передано в очікування кур'єра"),
                (OrderStatus.COURIER_ASSIGNED, "Призначено кур'єра: Ігор Кур'єренко"),
                (OrderStatus.PICKED_UP, "Кур'єр забрав відправлення"),
            ],
        )

        _create_order(
            session,
            customer=customer_two,
            author=courier_two,
            sender_name="Павло Замовленко",
            sender_phone="+380671000006",
            pickup_address="м. Львів, вул. Городоцька, 100",
            recipient_name="Орест Данилів",
            recipient_phone="+380661231212",
            delivery_address="м. Львів, вул. Зелена, 45, кв. 9",
            package_description="Інструменти",
            package_weight=Decimal("5.000"),
            package_size=PackageSize.LARGE,
            delivery_type=DeliveryType.STANDARD,
            days_ahead=0,
            comment=None,
            courier=courier_two,
            transitions=[
                (OrderStatus.CONFIRMED, "Замовлення підтверджено"),
                (OrderStatus.WAITING_FOR_COURIER, "Передано в очікування кур'єра"),
                (OrderStatus.COURIER_ASSIGNED, "Призначено кур'єра: Марія Веломоторенко"),
                (OrderStatus.PICKED_UP, "Кур'єр забрав відправлення"),
                (OrderStatus.IN_TRANSIT, "Кур'єр у дорозі до одержувача"),
            ],
        )

        _create_order(
            session,
            customer=customer_two,
            author=courier_two,
            sender_name="Павло Замовленко",
            sender_phone="+380671000006",
            pickup_address="м. Львів, вул. Стрийська, 30, офіс 12",
            recipient_name="Христина Байда",
            recipient_phone="+380662345678",
            delivery_address="м. Львів, вул. Городоцька, 100",
            package_description="Документи",
            package_weight=Decimal("0.500"),
            package_size=PackageSize.SMALL,
            delivery_type=DeliveryType.EXPRESS,
            days_ahead=0,
            comment=None,
            courier=courier_two,
            transitions=[
                (OrderStatus.CONFIRMED, "Замовлення підтверджено"),
                (OrderStatus.WAITING_FOR_COURIER, "Передано в очікування кур'єра"),
                (OrderStatus.COURIER_ASSIGNED, "Призначено кур'єра: Марія Веломоторенко"),
                (OrderStatus.PICKED_UP, "Кур'єр забрав відправлення"),
                (OrderStatus.IN_TRANSIT, "Кур'єр у дорозі до одержувача"),
                (OrderStatus.DELIVERED, "Доставлено одержувачу"),
            ],
        )

        _create_order(
            session,
            customer=customer_one,
            author=courier_one,
            sender_name="Олена Клієнтенко",
            sender_phone="+380671000005",
            pickup_address="м. Київ, вул. Хрещатик, 22, кв. 14",
            recipient_name="Руслан Петренко",
            recipient_phone="+380687651234",
            delivery_address="м. Київ, пр. Науки, 12, під'їзд 2",
            package_description="Квіти",
            package_weight=Decimal("1.000"),
            package_size=PackageSize.SMALL,
            delivery_type=DeliveryType.EXPRESS,
            days_ahead=0,
            comment=None,
            courier=courier_one,
            transitions=[
                (OrderStatus.CONFIRMED, "Замовлення підтверджено"),
                (OrderStatus.WAITING_FOR_COURIER, "Передано в очікування кур'єра"),
                (OrderStatus.COURIER_ASSIGNED, "Призначено кур'єра: Ігор Кур'єренко"),
                (OrderStatus.PICKED_UP, "Кур'єр забрав відправлення"),
                (OrderStatus.IN_TRANSIT, "Кур'єр у дорозі до одержувача"),
                (OrderStatus.DELIVERY_FAILED, "Одержувача немає на місці"),
            ],
        )

        session.commit()
        _spread_recent_orders(session)
        _seed_history(session, users)
        _demo_notifications(session)
        session.commit()
        print("Тестові дані створено.")
        _print_credentials()
    finally:
        session.close()


def _backfill_billing(session: Session) -> None:
    """Замовлення з частин 1-2 без вартості й рахунку - донараховуємо."""
    legacy = session.execute(select(Order).where(Order.price.is_(None))).scalars().all()
    for order in legacy:
        _finalize_billing(session, order)
    if legacy:
        print(f"Донараховано вартість і рахунки: {len(legacy)}")


def _spread_recent_orders(session: Session) -> None:
    """Розносимо демо-замовлення по останніх днях, щоб графіки були рівними."""
    orders = session.execute(select(Order).order_by(Order.id)).scalars().all()
    for index, order in enumerate(orders):
        shift = timedelta(days=index // 2, hours=index % 5 + 1)
        order.created_at -= shift
        order.updated_at -= shift
        for entry in session.execute(
            select(OrderStatusHistory).where(OrderStatusHistory.order_id == order.id)
        ).scalars():
            entry.created_at -= shift
        if order.invoice is not None:
            order.invoice.created_at -= shift
            order.invoice.updated_at -= shift
            if order.invoice.paid_at is not None:
                order.invoice.paid_at -= shift
    session.flush()


def _demo_notifications(session: Session) -> None:
    """Кілька сповіщень, щоб дзвіночок у демо не був порожнім."""
    orders = session.execute(select(Order).order_by(Order.id).limit(4)).scalars().all()
    service = NotificationService(session)
    for order in orders:
        service.order_created(order)


HISTORY_TARGET_ORDERS = 40


def _seed_history(session: Session, users: dict[str, User]) -> None:
    """Історичні замовлення за останні ~4 тижні: дані для графіків аналітики.

    Генератор детермінований (фіксоване зерно), тож демо завжди однакове.
    Запускається лише якщо в базі ще мало замовлень.
    """
    total = len(session.execute(select(Order.id)).all())
    if total >= HISTORY_TARGET_ORDERS // 2:
        return

    rng = random.Random(2026)
    now = datetime.now(UTC)
    courier_by_city = {
        "м. Київ": users["courier@courier.ua"],
        "м. Львів": users["courier2@courier.ua"],
    }
    customers = [users["customer1@courier.ua"], users["customer2@courier.ua"]]
    addresses = {
        city: [a for a in COORDS if a.startswith(city)] for city in courier_by_city
    }

    for _ in range(HISTORY_TARGET_ORDERS):
        city = "м. Київ" if rng.random() < 0.7 else "м. Львів"
        courier = courier_by_city[city]
        customer = rng.choice(customers)
        pickup, delivery = rng.sample(addresses[city], 2)
        if city == "м. Київ":
            weight = Decimal(str(rng.choice([0.3, 0.8, 1.5, 3, 6, 10])))
            size = PackageSize.SMALL if weight < 2 else PackageSize.MEDIUM
        else:
            weight = Decimal(str(rng.choice([0.5, 2, 5, 12, 20])))
            size = PackageSize.SMALL if weight < 2 else (
                PackageSize.MEDIUM if weight < 10 else PackageSize.LARGE
            )
        hour_kyiv = rng.choices(
            range(8, 21), weights=[3, 6, 8, 8, 7, 6, 6, 7, 8, 6, 4, 2, 1]
        )[0]
        created = (now - timedelta(days=rng.randint(1, 28))).replace(
            hour=max(0, hour_kyiv - 2), minute=rng.randint(0, 59), second=0, microsecond=0
        )

        roll = rng.random()
        base = [
            (OrderStatus.CONFIRMED, "Замовлення підтверджено"),
            (OrderStatus.WAITING_FOR_COURIER, "Передано в очікування кур'єра"),
            (OrderStatus.COURIER_ASSIGNED, f"Призначено кур'єра: {courier.full_name}"),
            (OrderStatus.PICKED_UP, "Кур'єр забрав відправлення"),
            (OrderStatus.IN_TRANSIT, "Кур'єр у дорозі до одержувача"),
        ]
        offsets = [10, 15, 25, 25 + rng.randint(15, 40), 0]
        offsets[4] = offsets[3] + rng.randint(5, 15)
        if roll < 0.76:
            transitions = base + [(OrderStatus.DELIVERED, "Доставлено одержувачу")]
            offsets.append(offsets[4] + rng.randint(25, 110))
        elif roll < 0.88:
            transitions = base + [(OrderStatus.DELIVERY_FAILED, "Одержувача немає на місці")]
            offsets.append(offsets[4] + rng.randint(20, 60))
        else:
            transitions = [(OrderStatus.CANCELLED, "Клієнт передумав")]
            offsets = [rng.randint(5, 90)]

        _create_order(
            session,
            customer=customer,
            author=courier if len(transitions) > 1 else customer,
            sender_name=customer.full_name,
            sender_phone=customer.phone,
            pickup_address=pickup,
            recipient_name=rng.choice(["Андрій Бондар", "Світлана Гриценко", "Тарас Мельник"]),
            recipient_phone="+380931112233",
            delivery_address=delivery,
            package_description=rng.choice(
                ["Документи", "Подарунок", "Одяг", "Книги", "Електроніка"]
            ),
            package_weight=weight,
            package_size=size,
            delivery_type=DeliveryType.EXPRESS if rng.random() < 0.3 else DeliveryType.STANDARD,
            days_ahead=-1,
            comment=None,
            courier=courier,
            transitions=transitions,
            created_at=created,
            offsets_min=offsets,
        )
    print(f"Згенеровано історичних замовлень для аналітики: {HISTORY_TARGET_ORDERS}")


def _print_credentials() -> None:
    print("\nТестові облікові записи (пароль для всіх однаковий):")
    for data in SEED_USERS:
        print(f"  {str(data['role'].value):<11} {data['email']:<26} {DEFAULT_PASSWORD}")  # type: ignore[union-attr]


if __name__ == "__main__":
    seed()
