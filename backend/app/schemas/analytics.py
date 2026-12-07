"""Схеми розширеної аналітики."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field


class AnalyticsKpi(BaseModel):
    total_orders: int
    active_orders: int
    delivered: int
    failed: int
    cancelled: int
    success_rate: float | None = Field(
        description="Частка успішних серед доставлених і невдалих, %"
    )
    revenue_billed: Decimal = Field(description="Сума виставлених рахунків (без скасованих)")
    revenue_paid: Decimal = Field(description="Сума оплачених рахунків")
    average_price: Decimal | None
    average_delivery_minutes: float | None = Field(
        description="Середній час від призначення кур'єра до доставки"
    )


class DayPoint(BaseModel):
    date: date
    orders: int
    revenue: Decimal


class HourPoint(BaseModel):
    hour: int
    orders: int


class CountItem(BaseModel):
    key: str
    count: int


class CourierKpi(BaseModel):
    courier_id: int
    courier_name: str
    assigned_total: int
    delivered: int
    failed: int
    in_progress: int
    success_rate: float | None
    average_delivery_minutes: float | None
    revenue_delivered: Decimal


class AnalyticsOverview(BaseModel):
    date_from: date
    date_to: date
    kpi: AnalyticsKpi
    by_day: list[DayPoint]
    by_hour: list[HourPoint]
    by_status: list[CountItem]
    by_delivery_type: list[CountItem]
    couriers: list[CourierKpi]
