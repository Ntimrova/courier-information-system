"""Профіль кур'єра: транспорт, зона роботи, графік, денний ліміт."""

from __future__ import annotations

from datetime import time
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, String, Time
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.enums import VehicleType
from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:  # pragma: no cover
    from app.models.user import User


class CourierProfile(Base, TimestampMixin):
    """Додаткові дані користувача з роллю COURIER."""

    __tablename__ = "courier_profiles"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True, index=True
    )
    vehicle_type: Mapped[VehicleType] = mapped_column(
        SAEnum(VehicleType, name="vehicle_type", native_enum=True, validate_strings=True),
        nullable=False,
        default=VehicleType.ON_FOOT,
    )
    work_zone: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    shift_start: Mapped[time] = mapped_column(Time(), nullable=False, default=time(9, 0))
    shift_end: Mapped[time] = mapped_column(Time(), nullable=False, default=time(18, 0))
    max_daily_orders: Mapped[int] = mapped_column(Integer, nullable=False, default=20)

    user: Mapped[User] = relationship(back_populates="courier_profile")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<CourierProfile user_id={self.user_id} vehicle={self.vehicle_type}>"
