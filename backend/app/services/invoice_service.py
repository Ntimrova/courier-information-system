"""Рахунки за доставку й імітація онлайн-оплати."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.core.enums import InvoiceStatus, OrderStatus, PaymentMethod, UserRole
from app.core.errors import (
    AppError,
    BusinessRuleError,
    NotFoundError,
    PermissionDeniedError,
)
from app.core.pagination import Page, PageParams
from app.models.invoice import Invoice
from app.models.order import Order
from app.models.user import User
from app.repositories.order_repository import OrderRepository
from app.schemas.billing import InvoiceListItem, InvoiceRead, PaymentRequest
from app.services.notification_service import NotificationService
from app.services.tariff_service import TariffService

STAFF_ROLES = frozenset({UserRole.ADMIN, UserRole.DISPATCHER})

#: Тестова картка, яку «банк» завжди відхиляє.
DECLINED_TEST_CARD = "4000000000000002"

PAYMENT_LABELS = {PaymentMethod.CARD: "картка", PaymentMethod.CASH: "готівка"}


class PaymentDeclinedError(AppError):
    status_code = 402
    code = "PAYMENT_DECLINED"
    message = "Платіж відхилено банком"


def invoice_number(tracking_number: str) -> str:
    """LDC-2026-000001 -> INV-2026-000001: номер рахунку збігається з номером замовлення."""
    return tracking_number.replace("LDC", "INV", 1)


class InvoiceService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.orders = OrderRepository(session)
        self.notifications = NotificationService(session)

    # ------------------------------------------------------------------
    # Життєвий цикл рахунку (без commit - його робить виклик замовлення)
    # ------------------------------------------------------------------

    def issue_for_order(self, order: Order) -> Invoice | None:
        """Створює рахунок, якщо вартість замовлення відома і рахунку ще немає."""
        if order.invoice is not None:
            return order.invoice
        if order.price is None:
            # Замовлення з частини 1-2 створювалися без вартості - рахуємо тепер.
            TariffService(self.session).price_order(order)
        invoice = Invoice(
            number=invoice_number(order.tracking_number),
            order_id=order.id,
            amount=order.price,
            status=InvoiceStatus.ISSUED,
        )
        self.session.add(invoice)
        order.invoice = invoice
        return invoice

    def refresh_amount(self, order: Order) -> None:
        """Після зміни параметрів замовлення оновлює суму неоплаченого рахунку."""
        invoice = order.invoice
        if invoice is not None and invoice.status == InvoiceStatus.ISSUED and order.price:
            invoice.amount = order.price

    def on_order_cancelled(self, order: Order) -> None:
        invoice = order.invoice
        if invoice is None:
            return
        if invoice.status == InvoiceStatus.PAID:
            invoice.status = InvoiceStatus.REFUNDED
        elif invoice.status == InvoiceStatus.ISSUED:
            invoice.status = InvoiceStatus.CANCELLED

    # ------------------------------------------------------------------
    # Доступ
    # ------------------------------------------------------------------

    @staticmethod
    def _ensure_can_view(order: Order, user: User) -> None:
        if user.role in STAFF_ROLES:
            return
        if user.role == UserRole.CUSTOMER and order.customer_id == user.id:
            return
        raise PermissionDeniedError("Рахунок доступний лише власнику замовлення та персоналу")

    def _load_order(self, order_id: int) -> Order:
        order = self.orders.get_by_id(order_id)
        if order is None:
            raise NotFoundError("Замовлення не знайдено", code="ORDER_NOT_FOUND")
        return order

    @staticmethod
    def _to_read(invoice: Invoice, order: Order) -> InvoiceRead:
        customer = order.customer
        return InvoiceRead(
            id=invoice.id,
            number=invoice.number,
            order_id=order.id,
            tracking_number=order.tracking_number,
            amount=invoice.amount,
            status=invoice.status,
            payment_method=invoice.payment_method,
            paid_at=invoice.paid_at,
            transaction_id=invoice.transaction_id,
            card_last4=invoice.card_last4,
            created_at=invoice.created_at,
            customer_name=customer.full_name if customer else "",
            customer_email=customer.email if customer else "",
            sender_name=order.sender_name,
            pickup_address=order.pickup_address,
            recipient_name=order.recipient_name,
            delivery_address=order.delivery_address,
            package_description=order.package_description,
            package_weight=order.package_weight,
            package_size=order.package_size,
            delivery_type=order.delivery_type,
            distance_km=order.distance_km,
            desired_delivery_date=order.desired_delivery_date,
        )

    # ------------------------------------------------------------------
    # Дії користувача
    # ------------------------------------------------------------------

    def get_for_order(self, order_id: int, *, user: User) -> InvoiceRead:
        order = self._load_order(order_id)
        self._ensure_can_view(order, user)
        invoice = self.issue_for_order(order)
        if invoice is None:
            raise NotFoundError("Для цього замовлення ще немає рахунку", code="INVOICE_NOT_FOUND")
        self.session.commit()
        self.session.refresh(invoice)
        return self._to_read(invoice, order)

    def pay(self, order_id: int, payload: PaymentRequest, *, user: User) -> InvoiceRead:
        order = self._load_order(order_id)
        self._ensure_can_view(order, user)

        if payload.method == PaymentMethod.CASH and user.role not in STAFF_ROLES:
            raise PermissionDeniedError(
                "Оплату готівкою підтверджує диспетчер або адміністратор"
            )
        if order.status == OrderStatus.CANCELLED:
            raise BusinessRuleError("Замовлення скасоване, оплата неможлива")

        invoice = self.issue_for_order(order)
        if invoice is None:
            raise NotFoundError("Для цього замовлення ще немає рахунку", code="INVOICE_NOT_FOUND")
        # Фіксуємо щойно виставлений рахунок, щоб відмова нижче його не втратила.
        self.session.commit()
        if invoice.status == InvoiceStatus.PAID:
            raise BusinessRuleError("Рахунок уже сплачено", code="ALREADY_PAID")
        if invoice.status != InvoiceStatus.ISSUED:
            raise BusinessRuleError("Цей рахунок не можна оплатити")

        if payload.method == PaymentMethod.CARD:
            if payload.card_number == DECLINED_TEST_CARD:
                raise PaymentDeclinedError(
                    "Банк відхилив платіж. Спробуйте іншу картку (тестовий режим)"
                )
            invoice.card_last4 = (payload.card_number or "")[-4:]

        invoice.status = InvoiceStatus.PAID
        invoice.payment_method = payload.method
        invoice.paid_at = datetime.now(UTC)
        invoice.transaction_id = f"TXN-{uuid.uuid4().hex[:12].upper()}"

        self.notifications.payment_received(
            order,
            amount=f"{invoice.amount}",
            method_label=PAYMENT_LABELS[payload.method],
        )
        self.session.commit()
        self.session.refresh(invoice)
        return self._to_read(invoice, order)

    def list_invoices(
        self,
        *,
        user: User,
        page: PageParams,
        status: InvoiceStatus | None = None,
    ) -> Page[InvoiceListItem]:
        if user.role not in STAFF_ROLES and user.role != UserRole.CUSTOMER:
            return Page(items=[], total=0, page=page.page, page_size=page.page_size)

        conditions = []
        if user.role == UserRole.CUSTOMER:
            conditions.append(Order.customer_id == user.id)
        if status is not None:
            conditions.append(Invoice.status == status)

        base = select(Invoice).join(Order, Order.id == Invoice.order_id).where(*conditions)
        total = int(
            self.session.execute(
                select(func.count())
                .select_from(Invoice)
                .join(Order, Order.id == Invoice.order_id)
                .where(*conditions)
            ).scalar_one()
        )
        rows = (
            self.session.execute(
                base.options(joinedload(Invoice.order).joinedload(Order.customer))
                .order_by(Invoice.created_at.desc(), Invoice.id.desc())
                .offset(page.offset)
                .limit(page.limit)
            )
            .unique()
            .scalars()
            .all()
        )
        items = [
            InvoiceListItem(
                id=invoice.id,
                number=invoice.number,
                order_id=invoice.order_id,
                tracking_number=invoice.order.tracking_number,
                amount=invoice.amount,
                status=invoice.status,
                payment_method=invoice.payment_method,
                paid_at=invoice.paid_at,
                created_at=invoice.created_at,
                customer_name=invoice.order.customer.full_name if invoice.order.customer else "",
            )
            for invoice in rows
        ]
        return Page(items=items, total=total, page=page.page, page_size=page.page_size)
