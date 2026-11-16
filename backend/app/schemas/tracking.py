"""Публічна схема відстеження замовлення за tracking number.

Віддає лише статус і таймлайн - жодних імен, телефонів чи адрес,
бо ендпоінт доступний без входу в систему.
"""

from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, Field

from app.core.enums import DeliveryType, OrderStatus


class TrackingHistoryItem(BaseModel):
    status: OrderStatus
    status_label: str
    created_at: datetime
    comment: str | None = None


class TrackingRead(BaseModel):
    tracking_number: str
    status: OrderStatus
    status_label: str
    delivery_type: DeliveryType
    desired_delivery_date: date
    created_at: datetime
    history: list[TrackingHistoryItem] = Field(default_factory=list)
