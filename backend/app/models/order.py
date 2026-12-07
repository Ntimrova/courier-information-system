"""Модель замовлення."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
)
from sqlalchemy import (
    Enum as SAEnum,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.enums import DeliveryType, OrderStatus, PackageSize
from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:  # pragma: no cover
    from app.models.delivery_proof import DeliveryProof
    from app.models.invoice import Invoice
    from app.models.order_status_history import OrderStatusHistory
    from app.models.user import User


class Order(Base, TimestampMixin):
    """Замовлення на доставку."""

    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    tracking_number: Mapped[str] = mapped_column(
        String(32), nullable=False, unique=True, index=True
    )
    customer_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    courier_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )

    # Відправник і місце забору
    sender_name: Mapped[str] = mapped_column(String(160), nullable=False)
    sender_phone: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    pickup_address: Mapped[str] = mapped_column(String(300), nullable=False)
    pickup_lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    pickup_lng: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Одержувач і місце доставки
    recipient_name: Mapped[str] = mapped_column(String(160), nullable=False)
    recipient_phone: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    delivery_address: Mapped[str] = mapped_column(String(300), nullable=False)
    delivery_lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    delivery_lng: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Відправлення
    package_description: Mapped[str] = mapped_column(String(500), nullable=False)
    package_weight: Mapped[Decimal] = mapped_column(Numeric(7, 3), nullable=False)
    package_size: Mapped[PackageSize] = mapped_column(
        SAEnum(PackageSize, name="package_size", native_enum=True, validate_strings=True),
        nullable=False,
    )
    delivery_type: Mapped[DeliveryType] = mapped_column(
        SAEnum(DeliveryType, name="delivery_type", native_enum=True, validate_strings=True),
        nullable=False,
        default=DeliveryType.STANDARD,
        index=True,
    )
    desired_delivery_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)

    status: Mapped[OrderStatus] = mapped_column(
        SAEnum(OrderStatus, name="order_status", native_enum=True, validate_strings=True),
        nullable=False,
        default=OrderStatus.CREATED,
        index=True,
    )
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Вартість за тарифною сіткою (частина 3)
    price: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    distance_km: Mapped[float | None] = mapped_column(Float, nullable=True)

    customer: Mapped[User] = relationship(back_populates="orders", foreign_keys=[customer_id])
    courier: Mapped[User | None] = relationship(
        back_populates="assigned_orders", foreign_keys=[courier_id]
    )
    invoice: Mapped[Invoice | None] = relationship(
        back_populates="order", cascade="all, delete-orphan", uselist=False
    )
    delivery_proof: Mapped[DeliveryProof | None] = relationship(
        back_populates="order", cascade="all, delete-orphan", uselist=False
    )
    status_history: Mapped[list[OrderStatusHistory]] = relationship(
        back_populates="order",
        cascade="all, delete-orphan",
        order_by="OrderStatusHistory.created_at",
    )

    __table_args__ = (
        CheckConstraint("package_weight > 0", name="package_weight_positive"),
        CheckConstraint(
            "pickup_address <> delivery_address", name="addresses_must_differ"
        ),
        Index("ix_orders_status_created_at", "status", "created_at"),
        Index("ix_orders_customer_id_status", "customer_id", "status"),
        Index("ix_orders_courier_id_status", "courier_id", "status"),
    )

    @property
    def payment_status(self):  # type: ignore[no-untyped-def]
        """Стан рахунку або None, якщо рахунку ще немає."""
        return self.invoice.status if self.invoice is not None else None

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Order id={self.id} tracking={self.tracking_number!r} status={self.status}>"
