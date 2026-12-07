"""Тарифна сітка: єдиний рядок із коефіцієнтами розрахунку вартості."""

from __future__ import annotations

from decimal import Decimal

from sqlalchemy import Numeric
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin


class Tariff(Base, TimestampMixin):
    """Поточні тарифи. Рядок один (id=1), адміністратор редагує його значення."""

    __tablename__ = "tariffs"

    id: Mapped[int] = mapped_column(primary_key=True)
    base_fee: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    per_kg: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    per_km: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    size_small_multiplier: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    size_medium_multiplier: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    size_large_multiplier: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    express_multiplier: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    min_price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
