"""Схеми тарифної сітки та розрахунку вартості."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.core.enums import DeliveryType, PackageSize
from app.schemas.common import TrimmedStr

Money = Annotated[Decimal, Field(ge=Decimal("0"), le=Decimal("100000"), decimal_places=2)]
Multiplier = Annotated[Decimal, Field(ge=Decimal("0.1"), le=Decimal("10"), decimal_places=2)]


class TariffRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    base_fee: Decimal
    per_kg: Decimal
    per_km: Decimal
    size_small_multiplier: Decimal
    size_medium_multiplier: Decimal
    size_large_multiplier: Decimal
    express_multiplier: Decimal
    min_price: Decimal
    updated_at: datetime


class TariffUpdate(BaseModel):
    """Адміністратор змінює будь-які коефіцієнти сітки."""

    base_fee: Money | None = None
    per_kg: Money | None = None
    per_km: Money | None = None
    size_small_multiplier: Multiplier | None = None
    size_medium_multiplier: Multiplier | None = None
    size_large_multiplier: Multiplier | None = None
    express_multiplier: Multiplier | None = None
    min_price: Money | None = None


class QuoteRequest(BaseModel):
    """Запит на розрахунок вартості до створення замовлення."""

    package_weight: Decimal = Field(gt=Decimal("0"), le=Decimal("1000"))
    package_size: PackageSize
    delivery_type: DeliveryType = DeliveryType.STANDARD
    distance_km: float | None = Field(default=None, ge=0, le=5000)
    pickup_address: TrimmedStr | None = Field(default=None, max_length=300)
    delivery_address: TrimmedStr | None = Field(default=None, max_length=300)

    @model_validator(mode="after")
    def _check(self) -> QuoteRequest:
        return self


class QuoteResponse(BaseModel):
    base_fee: Decimal
    weight_part: Decimal
    distance_part: Decimal
    subtotal: Decimal
    size_multiplier: Decimal
    delivery_multiplier: Decimal
    total: Decimal
    distance_km: float
    distance_estimated: bool
    currency: str = "UAH"
