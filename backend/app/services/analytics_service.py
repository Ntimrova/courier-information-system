"""Розширена аналітика: KPI, навантаження, ефективність кур'єрів, експорт у CSV."""

from __future__ import annotations

import csv
import io
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session, aliased, joinedload

from app.core.enums import (
    ACTIVE_STATUSES,
    DeliveryType,
    InvoiceStatus,
    OrderStatus,
    UserRole,
)
from app.core.errors import PermissionDeniedError, ValidationError
from app.models.invoice import Invoice
from app.models.order import Order
from app.models.order_status_history import OrderStatusHistory
from app.models.user import User
from app.schemas.analytics import (
    AnalyticsKpi,
    AnalyticsOverview,
    CountItem,
    CourierKpi,
    DayPoint,
    HourPoint,
)
from app.services.status_rules import status_label

STAFF_ROLES = frozenset({UserRole.ADMIN, UserRole.DISPATCHER})

#: Дати й години в звітах рахуємо за київським часом, а не за UTC сервера.
REPORT_TZ = "Europe/Kyiv"

DEFAULT_PERIOD_DAYS = 30
MAX_PERIOD_DAYS = 366

DELIVERY_TYPE_LABELS = {DeliveryType.STANDARD: "Стандартна", DeliveryType.EXPRESS: "Експрес"}
SIZE_LABELS = {"SMALL": "Малий", "MEDIUM": "Середній", "LARGE": "Великий"}
INVOICE_LABELS = {
    InvoiceStatus.ISSUED: "Очікує оплати",
    InvoiceStatus.PAID: "Сплачено",
    InvoiceStatus.CANCELLED: "Скасовано",
    InvoiceStatus.REFUNDED: "Повернено",
}


def _local_date():  # noqa: ANN202
    return func.date(func.timezone(REPORT_TZ, Order.created_at))


def _rate(delivered: int, failed: int) -> float | None:
    finished = delivered + failed
    return round(delivered / finished * 100, 1) if finished else None


class AnalyticsService:
    def __init__(self, session: Session) -> None:
        self.session = session

    # ------------------------------------------------------------------

    @staticmethod
    def _ensure_staff(user: User) -> None:
        if user.role not in STAFF_ROLES:
            raise PermissionDeniedError("Аналітика доступна лише диспетчеру й адміністратору")

    @staticmethod
    def resolve_period(date_from: date | None, date_to: date | None) -> tuple[date, date]:
        end = date_to or date.today()
        start = date_from or end - timedelta(days=DEFAULT_PERIOD_DAYS - 1)
        if start > end:
            raise ValidationError("Початок періоду не може бути пізніше за кінець")
        if (end - start).days + 1 > MAX_PERIOD_DAYS:
            raise ValidationError(f"Максимальний період - {MAX_PERIOD_DAYS} днів")
        return start, end

    @staticmethod
    def _in_period(start: date, end: date):  # noqa: ANN205
        return and_(_local_date() >= start, _local_date() <= end)

    @staticmethod
    def _delivery_minutes():  # noqa: ANN205
        """Хвилини від останнього призначення кур'єра до вручення (вираз для AVG)."""
        delivered = aliased(OrderStatusHistory)
        assigned = OrderStatusHistory
        last_assigned = (
            select(func.max(assigned.created_at))
            .where(
                assigned.order_id == Order.id,
                assigned.new_status == OrderStatus.COURIER_ASSIGNED,
            )
            .correlate(Order)
            .scalar_subquery()
        )
        delivered_at = (
            select(func.max(delivered.created_at))
            .where(delivered.order_id == Order.id, delivered.new_status == OrderStatus.DELIVERED)
            .correlate(Order)
            .scalar_subquery()
        )
        return func.extract("epoch", delivered_at - last_assigned) / 60

    # ------------------------------------------------------------------

    def overview(
        self, *, user: User, date_from: date | None, date_to: date | None
    ) -> AnalyticsOverview:
        self._ensure_staff(user)
        start, end = self.resolve_period(date_from, date_to)
        in_period = self._in_period(start, end)

        # --- Статуси та типи доставки ---
        status_rows = self.session.execute(
            select(Order.status, func.count()).where(in_period).group_by(Order.status)
        ).all()
        by_status = {OrderStatus(row[0]): int(row[1]) for row in status_rows}

        type_rows = self.session.execute(
            select(Order.delivery_type, func.count()).where(in_period).group_by(Order.delivery_type)
        ).all()
        by_type = {DeliveryType(row[0]): int(row[1]) for row in type_rows}

        total = sum(by_status.values())
        delivered = by_status.get(OrderStatus.DELIVERED, 0)
        failed = by_status.get(OrderStatus.DELIVERY_FAILED, 0)
        cancelled = by_status.get(OrderStatus.CANCELLED, 0)
        active = sum(count for status, count in by_status.items() if status in ACTIVE_STATUSES)

        # --- Гроші ---
        billed = self.session.execute(
            select(func.coalesce(func.sum(Invoice.amount), 0))
            .join(Order, Order.id == Invoice.order_id)
            .where(in_period, Invoice.status.in_([InvoiceStatus.ISSUED, InvoiceStatus.PAID]))
        ).scalar_one()
        paid = self.session.execute(
            select(func.coalesce(func.sum(Invoice.amount), 0))
            .join(Order, Order.id == Invoice.order_id)
            .where(in_period, Invoice.status == InvoiceStatus.PAID)
        ).scalar_one()
        avg_price = self.session.execute(
            select(func.avg(Order.price)).where(in_period, Order.status != OrderStatus.CANCELLED)
        ).scalar_one()
        avg_minutes = self.session.execute(
            select(func.avg(self._delivery_minutes())).where(
                in_period, Order.status == OrderStatus.DELIVERED
            )
        ).scalar_one()

        kpi = AnalyticsKpi(
            total_orders=total,
            active_orders=active,
            delivered=delivered,
            failed=failed,
            cancelled=cancelled,
            success_rate=_rate(delivered, failed),
            revenue_billed=Decimal(billed),
            revenue_paid=Decimal(paid),
            average_price=Decimal(avg_price).quantize(Decimal("0.01")) if avg_price else None,
            average_delivery_minutes=round(float(avg_minutes), 1) if avg_minutes else None,
        )

        return AnalyticsOverview(
            date_from=start,
            date_to=end,
            kpi=kpi,
            by_day=self._by_day(start, end, in_period),
            by_hour=self._by_hour(in_period),
            by_status=[
                CountItem(key=status.value, count=by_status.get(status, 0))
                for status in OrderStatus
            ],
            by_delivery_type=[
                CountItem(key=kind.value, count=by_type.get(kind, 0)) for kind in DeliveryType
            ],
            couriers=self._courier_kpis(in_period),
        )

    def _by_day(self, start: date, end: date, in_period) -> list[DayPoint]:  # noqa: ANN001
        day = _local_date()
        rows = self.session.execute(
            select(
                day,
                func.count(func.distinct(Order.id)),
                func.coalesce(
                    func.sum(Invoice.amount).filter(
                        Invoice.status.in_([InvoiceStatus.ISSUED, InvoiceStatus.PAID])
                    ),
                    0,
                ),
            )
            .select_from(Order)
            .outerjoin(Invoice, Invoice.order_id == Order.id)
            .where(in_period)
            .group_by(day)
        ).all()
        by_date = {row[0]: (int(row[1]), Decimal(row[2])) for row in rows}
        points: list[DayPoint] = []
        current = start
        while current <= end:
            orders, revenue = by_date.get(current, (0, Decimal("0")))
            points.append(DayPoint(date=current, orders=orders, revenue=revenue))
            current += timedelta(days=1)
        return points

    def _by_hour(self, in_period) -> list[HourPoint]:  # noqa: ANN001
        hour = func.extract("hour", func.timezone(REPORT_TZ, Order.created_at))
        rows = self.session.execute(
            select(hour, func.count()).where(in_period).group_by(hour)
        ).all()
        counts = {int(row[0]): int(row[1]) for row in rows}
        return [HourPoint(hour=h, orders=counts.get(h, 0)) for h in range(24)]

    def _courier_kpis(self, in_period) -> list[CourierKpi]:  # noqa: ANN001
        active_statuses = list(ACTIVE_STATUSES)
        rows = self.session.execute(
            select(
                Order.courier_id,
                func.count(),
                func.count().filter(Order.status == OrderStatus.DELIVERED),
                func.count().filter(Order.status == OrderStatus.DELIVERY_FAILED),
                func.count().filter(Order.status.in_(active_statuses)),
                func.coalesce(
                    func.sum(Order.price).filter(Order.status == OrderStatus.DELIVERED), 0
                ),
                func.avg(self._delivery_minutes()).filter(Order.status == OrderStatus.DELIVERED),
            )
            .where(in_period, Order.courier_id.is_not(None))
            .group_by(Order.courier_id)
        ).all()
        stats = {row[0]: row for row in rows}

        couriers = (
            self.session.execute(
                select(User).where(User.role == UserRole.COURIER).order_by(User.last_name, User.id)
            )
            .scalars()
            .all()
        )
        result: list[CourierKpi] = []
        for courier in couriers:
            row = stats.get(courier.id)
            delivered = int(row[2]) if row else 0
            failed = int(row[3]) if row else 0
            result.append(
                CourierKpi(
                    courier_id=courier.id,
                    courier_name=courier.full_name,
                    assigned_total=int(row[1]) if row else 0,
                    delivered=delivered,
                    failed=failed,
                    in_progress=int(row[4]) if row else 0,
                    success_rate=_rate(delivered, failed),
                    average_delivery_minutes=(
                        round(float(row[6]), 1) if row and row[6] is not None else None
                    ),
                    revenue_delivered=Decimal(row[5]) if row else Decimal("0"),
                )
            )
        result.sort(key=lambda item: (-item.delivered, item.courier_name))
        return result

    # ------------------------------------------------------------------
    # Експорт
    # ------------------------------------------------------------------

    @staticmethod
    def _to_csv(header: list[str], rows: list[list[object]]) -> str:
        """CSV з BOM і роздільником `;` - так його коректно відкриває Excel (укр. локаль)."""
        buffer = io.StringIO()
        writer = csv.writer(buffer, delimiter=";", lineterminator="\r\n")
        writer.writerow(header)
        writer.writerows(rows)
        return "﻿" + buffer.getvalue()

    def export_orders_csv(
        self, *, user: User, date_from: date | None, date_to: date | None
    ) -> tuple[str, str]:
        self._ensure_staff(user)
        start, end = self.resolve_period(date_from, date_to)
        orders = (
            self.session.execute(
                select(Order)
                .options(
                    joinedload(Order.customer),
                    joinedload(Order.courier),
                    joinedload(Order.invoice),
                )
                .where(self._in_period(start, end))
                .order_by(Order.created_at.asc(), Order.id.asc())
            )
            .unique()
            .scalars()
            .all()
        )
        rows = [
            [
                order.tracking_number,
                order.created_at.strftime("%Y-%m-%d %H:%M"),
                status_label(order.status),
                order.customer.full_name if order.customer else "",
                order.courier.full_name if order.courier else "",
                DELIVERY_TYPE_LABELS[order.delivery_type],
                SIZE_LABELS.get(order.package_size.value, order.package_size.value),
                str(order.package_weight),
                order.distance_km if order.distance_km is not None else "",
                order.price if order.price is not None else "",
                INVOICE_LABELS[order.invoice.status] if order.invoice else "",
                order.pickup_address,
                order.delivery_address,
            ]
            for order in orders
        ]
        header = [
            "Номер",
            "Створено",
            "Статус",
            "Клієнт",
            "Кур'єр",
            "Тип доставки",
            "Розмір",
            "Вага, кг",
            "Відстань, км",
            "Вартість, грн",
            "Оплата",
            "Адреса забору",
            "Адреса доставки",
        ]
        return self._to_csv(header, rows), f"orders_{start}_{end}.csv"

    def export_couriers_csv(
        self, *, user: User, date_from: date | None, date_to: date | None
    ) -> tuple[str, str]:
        overview = self.overview(user=user, date_from=date_from, date_to=date_to)
        rows = [
            [
                item.courier_name,
                item.assigned_total,
                item.delivered,
                item.failed,
                item.in_progress,
                item.success_rate if item.success_rate is not None else "",
                item.average_delivery_minutes if item.average_delivery_minutes is not None else "",
                item.revenue_delivered,
            ]
            for item in overview.couriers
        ]
        header = [
            "Кур'єр",
            "Призначено",
            "Доставлено",
            "Невдало",
            "У роботі",
            "Успішність, %",
            "Середній час доставки, хв",
            "Виручка за доставлені, грн",
        ]
        return (
            self._to_csv(header, rows),
            f"couriers_{overview.date_from}_{overview.date_to}.csv",
        )
