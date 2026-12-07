"""Схеми сповіщень."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.core.enums import NotificationChannel, NotificationStatus


class NotificationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    order_id: int | None
    channel: NotificationChannel
    recipient: str
    subject: str
    body: str
    status: NotificationStatus
    is_read: bool
    created_at: datetime


class UnreadCount(BaseModel):
    unread: int
