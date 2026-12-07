"""Доступ до таблиці сповіщень."""

from __future__ import annotations

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.enums import NotificationChannel
from app.core.pagination import Page, PageParams
from app.models.notification import Notification


class NotificationRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def add(self, notification: Notification) -> Notification:
        self.session.add(notification)
        return notification

    def list_for_user(
        self,
        user_id: int,
        *,
        page: PageParams,
        channel: NotificationChannel | None = None,
        unread_only: bool = False,
        log_only: bool = False,
    ) -> Page[Notification]:
        conditions = [Notification.user_id == user_id]
        if channel is not None:
            conditions.append(Notification.channel == channel)
        if log_only:
            conditions.append(Notification.channel != NotificationChannel.IN_APP)
        if unread_only:
            conditions.append(Notification.is_read.is_(False))

        total = int(
            self.session.execute(
                select(func.count()).select_from(Notification).where(*conditions)
            ).scalar_one()
        )
        items = list(
            self.session.execute(
                select(Notification)
                .where(*conditions)
                .order_by(Notification.created_at.desc(), Notification.id.desc())
                .offset(page.offset)
                .limit(page.limit)
            )
            .scalars()
            .all()
        )
        return Page(items=items, total=total, page=page.page, page_size=page.page_size)

    def unread_count(self, user_id: int) -> int:
        return int(
            self.session.execute(
                select(func.count())
                .select_from(Notification)
                .where(
                    Notification.user_id == user_id,
                    Notification.channel == NotificationChannel.IN_APP,
                    Notification.is_read.is_(False),
                )
            ).scalar_one()
        )

    def get_for_user(self, notification_id: int, user_id: int) -> Notification | None:
        return self.session.execute(
            select(Notification).where(
                Notification.id == notification_id, Notification.user_id == user_id
            )
        ).scalar_one_or_none()

    def mark_all_read(self, user_id: int) -> int:
        result = self.session.execute(
            update(Notification)
            .where(Notification.user_id == user_id, Notification.is_read.is_(False))
            .values(is_read=True)
        )
        return result.rowcount or 0
