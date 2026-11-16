"""Публічне відстеження замовлення за tracking number, без входу в систему."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.errors import NotFoundError
from app.repositories.history_repository import HistoryRepository
from app.repositories.order_repository import OrderRepository
from app.schemas.tracking import TrackingHistoryItem, TrackingRead
from app.services import status_rules


class PublicTrackingService:
    """Жодних персональних даних - лише статус і таймлайн."""

    def __init__(self, session: Session) -> None:
        self.orders = OrderRepository(session)
        self.history = HistoryRepository(session)

    def track(self, tracking_number: str) -> TrackingRead:
        order = self.orders.get_by_tracking_number(tracking_number.strip().upper())
        if order is None:
            raise NotFoundError(
                "Замовлення з таким номером не знайдено", code="ORDER_NOT_FOUND"
            )

        entries = self.history.list_for_order(order.id)
        return TrackingRead(
            tracking_number=order.tracking_number,
            status=order.status,
            status_label=status_rules.status_label(order.status),
            delivery_type=order.delivery_type,
            desired_delivery_date=order.desired_delivery_date,
            created_at=order.created_at,
            history=[
                TrackingHistoryItem(
                    status=entry.new_status,
                    status_label=status_rules.status_label(entry.new_status),
                    created_at=entry.created_at,
                    comment=entry.comment,
                )
                for entry in entries
            ],
        )
