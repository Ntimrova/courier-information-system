"""Тарифи й розрахунок вартості замовлень."""

from __future__ import annotations

from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.enums import UserRole
from app.core.errors import PermissionDeniedError
from app.models.tariff import Tariff
from app.models.user import User
from app.schemas.tariff import QuoteRequest, QuoteResponse, TariffUpdate
from app.services.geocoding import geocode_address
from app.services.pricing import PriceBreakdown, calculate_price
from app.services.routing import road_distance_km

TARIFF_ID = 1


class TariffService:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get(self) -> Tariff:
        tariff = self.session.get(Tariff, TARIFF_ID)
        if tariff is None:
            # База без рядка тарифів (наприклад, після TRUNCATE) - створюємо типові значення.
            tariff = Tariff(
                id=TARIFF_ID,
                base_fee=Decimal("50"),
                per_kg=Decimal("5"),
                per_km=Decimal("8"),
                size_small_multiplier=Decimal("1.0"),
                size_medium_multiplier=Decimal("1.2"),
                size_large_multiplier=Decimal("1.5"),
                express_multiplier=Decimal("1.5"),
                min_price=Decimal("60"),
            )
            self.session.add(tariff)
            self.session.flush()
        return tariff

    def update(self, payload: TariffUpdate, *, user: User) -> Tariff:
        if user.role != UserRole.ADMIN:
            raise PermissionDeniedError("Змінювати тарифи може лише адміністратор")
        tariff = self.get()
        for field, value in payload.model_dump(exclude_unset=True).items():
            if value is not None:
                setattr(tariff, field, value)
        self.session.commit()
        self.session.refresh(tariff)
        return tariff

    @staticmethod
    def distance_between(
        pickup: tuple[float | None, float | None], delivery: tuple[float | None, float | None]
    ) -> float | None:
        """Відстань по дорогах між двома точками або None, якщо координат немає."""
        if None in pickup or None in delivery:
            return None
        return road_distance_km(pickup[0], pickup[1], delivery[0], delivery[1])  # type: ignore[arg-type]

    def price_for(
        self,
        *,
        weight_kg: Decimal,
        size,  # noqa: ANN001
        delivery_type,  # noqa: ANN001
        distance_km: float | None,
    ) -> PriceBreakdown:
        return calculate_price(
            self.get(),
            weight_kg=weight_kg,
            size=size,
            delivery_type=delivery_type,
            distance_km=distance_km,
        )

    def price_order(self, order) -> None:  # noqa: ANN001
        """Рахує вартість і відстань замовлення за його поточними параметрами."""
        distance = self.distance_between(
            (order.pickup_lat, order.pickup_lng), (order.delivery_lat, order.delivery_lng)
        )
        breakdown = self.price_for(
            weight_kg=order.package_weight,
            size=order.package_size,
            delivery_type=order.delivery_type,
            distance_km=distance,
        )
        order.price = breakdown.total
        order.distance_km = breakdown.distance_km if distance is not None else None

    def quote(self, payload: QuoteRequest) -> QuoteResponse:
        distance = payload.distance_km
        if (
            distance is None
            and payload.pickup_address
            and payload.delivery_address
            and settings.geocoding_enabled
        ):
            pickup = geocode_address(payload.pickup_address)
            delivery = geocode_address(payload.delivery_address)
            if pickup and delivery:
                distance = self.distance_between(pickup, delivery)
        breakdown = self.price_for(
            weight_kg=payload.package_weight,
            size=payload.package_size,
            delivery_type=payload.delivery_type,
            distance_km=distance,
        )
        return QuoteResponse(**breakdown.__dict__)
