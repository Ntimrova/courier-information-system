"""Схеми напівавтоматичного призначення кур'єра."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.core.enums import VehicleType
from app.schemas.user import UserShort


class CourierSuggestion(BaseModel):
    courier: UserShort
    score: int = Field(description="Бали відповідності, чим більше, тим краще")
    eligible: bool = Field(description="Чи можна призначити цього кур'єра")
    active_orders: int
    max_daily_orders: int
    vehicle_type: VehicleType | None = None
    work_zone: str = ""
    distance_to_pickup_km: float | None = None
    reasons: list[str] = Field(default_factory=list)


class AutoAssignAllResult(BaseModel):
    assigned: int
    skipped: int
    details: list[str] = Field(default_factory=list)
