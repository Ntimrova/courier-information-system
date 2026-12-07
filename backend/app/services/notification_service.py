"""Сповіщення про події замовлення: у застосунку, email та SMS.

Збій відправлення ніколи не ламає основну дію (зміну статусу, оплату):
помилка потрапляє в журнал зі статусом FAILED.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.enums import NotificationChannel, NotificationStatus, OrderStatus
from app.core.errors import NotFoundError
from app.core.pagination import Page, PageParams
from app.models.notification import Notification
from app.models.order import Order
from app.models.user import User
from app.repositories.notification_repository import NotificationRepository
from app.services import notification_providers as providers
from app.services.status_rules import status_label

#: Додаткова фраза до повідомлення про статус.
_STATUS_HINTS: dict[OrderStatus, str] = {
    OrderStatus.CONFIRMED: "Ми підтвердили ваше замовлення.",
    OrderStatus.WAITING_FOR_COURIER: "Шукаємо кур'єра для забору.",
    OrderStatus.COURIER_ASSIGNED: "Кур'єр уже призначений і скоро заїде за відправленням.",
    OrderStatus.PICKED_UP: "Кур'єр забрав відправлення.",
    OrderStatus.IN_TRANSIT: "Відправлення вже в дорозі до одержувача.",
    OrderStatus.DELIVERED: "Дякуємо, що обрали нашу службу доставки!",
    OrderStatus.DELIVERY_FAILED: "Ми зв'яжемося з вами, щоб домовитися про повторну доставку.",
    OrderStatus.CANCELLED: "Якщо ви вже сплатили, кошти буде повернуто.",
}


class NotificationService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.repo = NotificationRepository(session)

    # ------------------------------------------------------------------
    # Створення
    # ------------------------------------------------------------------

    def _dispatch(
        self,
        *,
        user: User,
        order: Order | None,
        subject: str,
        body: str,
        channels: tuple[NotificationChannel, ...],
    ) -> None:
        """Записує сповіщення по каналах; commit робить викликач."""
        for channel in channels:
            if channel == NotificationChannel.IN_APP:
                recipient, status = user.email, NotificationStatus.SENT
            elif channel == NotificationChannel.EMAIL:
                recipient = user.email
                status = providers.send_email(user.email, subject, body)
            else:
                recipient = user.phone
                status = providers.send_sms(user.phone, f"{subject}. {body}")

            self.repo.add(
                Notification(
                    user_id=user.id,
                    order_id=order.id if order is not None else None,
                    channel=channel,
                    recipient=recipient,
                    subject=subject,
                    body=body,
                    status=status,
                    # Email та SMS - це журнал відправлень, а не «непрочитане».
                    is_read=channel != NotificationChannel.IN_APP,
                )
            )

    def order_created(self, order: Order) -> None:
        customer = order.customer
        if customer is None:
            return
        price = f" Вартість доставки: {order.price} грн." if order.price is not None else ""
        self._dispatch(
            user=customer,
            order=order,
            subject=f"Замовлення {order.tracking_number} створено",
            body=f"Ми прийняли ваше замовлення.{price}",
            channels=(
                NotificationChannel.IN_APP,
                NotificationChannel.EMAIL,
                NotificationChannel.SMS,
            ),
        )

    def status_changed(self, order: Order, new_status: OrderStatus) -> None:
        """Клієнт дізнається про кожну зміну статусу, кур'єр - про нове призначення."""
        label = status_label(new_status)
        customer = order.customer
        if customer is not None:
            hint = _STATUS_HINTS.get(new_status, "")
            extra = ""
            if new_status == OrderStatus.COURIER_ASSIGNED and order.courier is not None:
                extra = f" Кур'єр: {order.courier.full_name}."
            self._dispatch(
                user=customer,
                order=order,
                subject=f"Замовлення {order.tracking_number}: {label}",
                body=f"Статус змінено на «{label}». {hint}{extra}".strip(),
                channels=(
                    NotificationChannel.IN_APP,
                    NotificationChannel.EMAIL,
                    NotificationChannel.SMS,
                ),
            )
        if new_status == OrderStatus.COURIER_ASSIGNED and order.courier is not None:
            self._dispatch(
                user=order.courier,
                order=order,
                subject=f"Нове замовлення {order.tracking_number}",
                body=f"Вам призначено забір за адресою: {order.pickup_address}.",
                channels=(NotificationChannel.IN_APP, NotificationChannel.SMS),
            )

    def payment_received(self, order: Order, *, amount: str, method_label: str) -> None:
        if order.customer is None:
            return
        self._dispatch(
            user=order.customer,
            order=order,
            subject=f"Оплата замовлення {order.tracking_number}",
            body=f"Отримано оплату {amount} грн ({method_label}). Дякуємо!",
            channels=(NotificationChannel.IN_APP, NotificationChannel.EMAIL),
        )

    # ------------------------------------------------------------------
    # Читання
    # ------------------------------------------------------------------

    def list_for_user(
        self,
        user: User,
        *,
        page: PageParams,
        channel: NotificationChannel | None,
        unread_only: bool,
        log_only: bool = False,
    ) -> Page[Notification]:
        return self.repo.list_for_user(
            user.id, page=page, channel=channel, unread_only=unread_only, log_only=log_only
        )

    def unread_count(self, user: User) -> int:
        return self.repo.unread_count(user.id)

    def mark_read(self, notification_id: int, user: User) -> Notification:
        notification = self.repo.get_for_user(notification_id, user.id)
        if notification is None:
            raise NotFoundError("Сповіщення не знайдено", code="NOTIFICATION_NOT_FOUND")
        notification.is_read = True
        self.session.commit()
        return notification

    def mark_all_read(self, user: User) -> int:
        changed = self.repo.mark_all_read(user.id)
        self.session.commit()
        return changed
