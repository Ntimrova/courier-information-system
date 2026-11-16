"""Схеми профілю кур'єра."""

from __future__ import annotations

from datetime import time

from pydantic import BaseModel, ConfigDict, Field

from app.core.enums import VehicleType


class CourierProfileRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    vehicle_type: VehicleType
    work_zone: str
    shift_start: time
    shift_end: time
    max_daily_orders: int


class CourierProfileUpdate(BaseModel):
    """Кур'єр редагує власний профіль."""

    vehicle_type: VehicleType | None = None
    work_zone: str | None = Field(default=None, max_length=160)
    shift_start: time | None = None
    shift_end: time | None = None
    max_daily_orders: int | None = Field(default=None, ge=1, le=200)
