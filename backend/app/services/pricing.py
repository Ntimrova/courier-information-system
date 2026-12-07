"""Розрахунок вартості доставки за тарифною сіткою.

Формула:
    підсумок = (базова ставка + вага * ціна_за_кг + відстань * ціна_за_км)
               * коефіцієнт_розміру * коефіцієнт_типу_доставки
і не менше за мінімальну вартість.

Функція `calculate_price` чиста: не торкається бази, тож її легко перевірити.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from app.core.enums import DeliveryType, PackageSize
from app.models.tariff import Tariff

TWO_PLACES = Decimal("0.01")

#: Відстань, яку беремо в розрахунок, коли адреси не вдалося геокодувати.
DEFAULT_DISTANCE_KM = 5.0


@dataclass(frozen=True)
class PriceBreakdown:
    base_fee: Decimal
    weight_part: Decimal
    distance_part: Decimal
    subtotal: Decimal
    size_multiplier: Decimal
    delivery_multiplier: Decimal
    total: Decimal
    distance_km: float
    distance_estimated: bool


def _money(value: Decimal) -> Decimal:
    return value.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def size_multiplier(tariff: Tariff, size: PackageSize) -> Decimal:
    return {
        PackageSize.SMALL: tariff.size_small_multiplier,
        PackageSize.MEDIUM: tariff.size_medium_multiplier,
        PackageSize.LARGE: tariff.size_large_multiplier,
    }[size]


def calculate_price(
    tariff: Tariff,
    *,
    weight_kg: Decimal,
    size: PackageSize,
    delivery_type: DeliveryType,
    distance_km: float | None,
) -> PriceBreakdown:
    """Вартість доставки з розбивкою по складових."""
    estimated = distance_km is None
    distance = DEFAULT_DISTANCE_KM if distance_km is None else float(distance_km)

    base = Decimal(tariff.base_fee)
    weight_part = Decimal(tariff.per_kg) * Decimal(weight_kg)
    distance_part = Decimal(tariff.per_km) * Decimal(str(round(distance, 3)))
    subtotal = base + weight_part + distance_part

    size_mult = Decimal(size_multiplier(tariff, size))
    delivery_mult = (
        Decimal(tariff.express_multiplier)
        if delivery_type == DeliveryType.EXPRESS
        else Decimal("1")
    )

    total = max(_money(subtotal * size_mult * delivery_mult), Decimal(tariff.min_price))
    return PriceBreakdown(
        base_fee=_money(base),
        weight_part=_money(weight_part),
        distance_part=_money(distance_part),
        subtotal=_money(subtotal),
        size_multiplier=size_mult,
        delivery_multiplier=delivery_mult,
        total=_money(total),
        distance_km=round(distance, 2),
        distance_estimated=estimated,
    )
