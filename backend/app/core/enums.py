"""Перелічення (enum), спільні для всієї системи."""

from __future__ import annotations

from enum import Enum


class UserRole(str, Enum):
    """Ролі користувачів системи."""

    ADMIN = "ADMIN"
    DISPATCHER = "DISPATCHER"
    COURIER = "COURIER"
    CUSTOMER = "CUSTOMER"


class OrderStatus(str, Enum):
    """Статуси замовлення, включно з кур'єрською доставкою (частина 2)."""

    CREATED = "CREATED"
    CONFIRMED = "CONFIRMED"
    WAITING_FOR_COURIER = "WAITING_FOR_COURIER"
    COURIER_ASSIGNED = "COURIER_ASSIGNED"
    PICKED_UP = "PICKED_UP"
    IN_TRANSIT = "IN_TRANSIT"
    DELIVERED = "DELIVERED"
    DELIVERY_FAILED = "DELIVERY_FAILED"
    CANCELLED = "CANCELLED"


class DeliveryType(str, Enum):
    """Тип доставки."""

    STANDARD = "STANDARD"
    EXPRESS = "EXPRESS"


class PackageSize(str, Enum):
    """Розмір відправлення."""

    SMALL = "SMALL"
    MEDIUM = "MEDIUM"
    LARGE = "LARGE"


class VehicleType(str, Enum):
    """Транспорт кур'єра."""

    ON_FOOT = "ON_FOOT"
    BIKE = "BIKE"
    MOPED = "MOPED"
    CAR = "CAR"


class InvoiceStatus(str, Enum):
    """Стан рахунку за доставку (частина 3)."""

    ISSUED = "ISSUED"
    PAID = "PAID"
    CANCELLED = "CANCELLED"
    REFUNDED = "REFUNDED"


class PaymentMethod(str, Enum):
    """Спосіб оплати рахунку."""

    CARD = "CARD"
    CASH = "CASH"


class NotificationChannel(str, Enum):
    """Канал сповіщення."""

    IN_APP = "IN_APP"
    EMAIL = "EMAIL"
    SMS = "SMS"


class NotificationStatus(str, Enum):
    """Результат відправлення сповіщення.

    SIMULATED - канал не налаштований (немає SMTP/SMS-шлюзу), повідомлення
    лише записано в журнал.
    """

    SENT = "SENT"
    SIMULATED = "SIMULATED"
    FAILED = "FAILED"


#: Статуси, доступні в першій частині системи.
PART_ONE_STATUSES: frozenset[OrderStatus] = frozenset(
    {
        OrderStatus.CREATED,
        OrderStatus.CONFIRMED,
        OrderStatus.WAITING_FOR_COURIER,
        OrderStatus.CANCELLED,
    }
)

#: Статуси кур'єрської доставки (частина 2).
DELIVERY_STATUSES: frozenset[OrderStatus] = frozenset(
    {
        OrderStatus.COURIER_ASSIGNED,
        OrderStatus.PICKED_UP,
        OrderStatus.IN_TRANSIT,
        OrderStatus.DELIVERED,
        OrderStatus.DELIVERY_FAILED,
    }
)

#: Статуси, у яких замовлення вважається активним (не завершене і не скасоване).
ACTIVE_STATUSES: frozenset[OrderStatus] = frozenset(
    {
        OrderStatus.CREATED,
        OrderStatus.CONFIRMED,
        OrderStatus.WAITING_FOR_COURIER,
        OrderStatus.COURIER_ASSIGNED,
        OrderStatus.PICKED_UP,
        OrderStatus.IN_TRANSIT,
    }
)

#: Статуси, у яких клієнт ще може редагувати або скасувати своє замовлення.
CUSTOMER_EDITABLE_STATUSES: frozenset[OrderStatus] = frozenset(
    {
        OrderStatus.CREATED,
        OrderStatus.CONFIRMED,
        OrderStatus.WAITING_FOR_COURIER,
    }
)

#: Статуси, у яких замовлення ще можна скасувати (до фізичного забору).
CANCELLABLE_STATUSES: frozenset[OrderStatus] = frozenset(
    {
        OrderStatus.CREATED,
        OrderStatus.CONFIRMED,
        OrderStatus.WAITING_FOR_COURIER,
        OrderStatus.COURIER_ASSIGNED,
    }
)

#: Статуси замовлення, якими може керувати сам кур'єр (з призначеного йому замовлення).
COURIER_SETTABLE_STATUSES: frozenset[OrderStatus] = frozenset(
    {
        OrderStatus.PICKED_UP,
        OrderStatus.IN_TRANSIT,
        OrderStatus.DELIVERED,
        OrderStatus.DELIVERY_FAILED,
    }
)

#: Статуси, у яких замовлення ще очікує на дії кур'єра (видиме на карті/маршруті).
COURIER_ACTIVE_STATUSES: frozenset[OrderStatus] = frozenset(
    {
        OrderStatus.COURIER_ASSIGNED,
        OrderStatus.PICKED_UP,
        OrderStatus.IN_TRANSIT,
    }
)
