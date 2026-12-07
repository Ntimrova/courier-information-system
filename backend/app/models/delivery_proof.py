"""Підтвердження доставки: підпис одержувача та/або фото."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base

if TYPE_CHECKING:  # pragma: no cover
    from app.models.order import Order


class DeliveryProof(Base):
    """Доказ вручення. Зображення зберігаються як data URL у тексті."""

    __tablename__ = "delivery_proofs"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(
        ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, unique=True, index=True
    )
    recipient_name: Mapped[str] = mapped_column(String(160), nullable=False)
    signature_data: Mapped[str | None] = mapped_column(Text, nullable=True)
    photo_data: Mapped[str | None] = mapped_column(Text, nullable=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    order: Mapped[Order] = relationship(back_populates="delivery_proof")

    __table_args__ = (
        CheckConstraint(
            "signature_data IS NOT NULL OR photo_data IS NOT NULL",
            name="proof_has_signature_or_photo",
        ),
    )
