"""Тарифи, рахунки й оплата, підтвердження доставки, сповіщення.

Revision ID: 0003_part3
Revises: 0002_courier_delivery
Create Date: 2026-12-07
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0003_part3"
down_revision: str | None = "0002_courier_delivery"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

invoice_status = postgresql.ENUM("ISSUED", "PAID", "CANCELLED", "REFUNDED", name="invoice_status")
payment_method = postgresql.ENUM("CARD", "CASH", name="payment_method")
notification_channel = postgresql.ENUM("IN_APP", "EMAIL", "SMS", name="notification_channel")
notification_status = postgresql.ENUM("SENT", "SIMULATED", "FAILED", name="notification_status")

_invoice_status = postgresql.ENUM(name="invoice_status", create_type=False)
_payment_method = postgresql.ENUM(name="payment_method", create_type=False)
_notification_channel = postgresql.ENUM(name="notification_channel", create_type=False)
_notification_status = postgresql.ENUM(name="notification_status", create_type=False)


def _timestamps() -> list[sa.Column]:
    return [
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    ]


def upgrade() -> None:
    bind = op.get_bind()
    for enum in (invoice_status, payment_method, notification_channel, notification_status):
        enum.create(bind, checkfirst=True)

    # --- Тарифна сітка ---
    tariffs = op.create_table(
        "tariffs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("base_fee", sa.Numeric(10, 2), nullable=False),
        sa.Column("per_kg", sa.Numeric(10, 2), nullable=False),
        sa.Column("per_km", sa.Numeric(10, 2), nullable=False),
        sa.Column("size_small_multiplier", sa.Numeric(5, 2), nullable=False),
        sa.Column("size_medium_multiplier", sa.Numeric(5, 2), nullable=False),
        sa.Column("size_large_multiplier", sa.Numeric(5, 2), nullable=False),
        sa.Column("express_multiplier", sa.Numeric(5, 2), nullable=False),
        sa.Column("min_price", sa.Numeric(10, 2), nullable=False),
        *_timestamps(),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_tariffs")),
    )
    op.bulk_insert(
        tariffs,
        [
            {
                "id": 1,
                "base_fee": 50,
                "per_kg": 5,
                "per_km": 8,
                "size_small_multiplier": 1.0,
                "size_medium_multiplier": 1.2,
                "size_large_multiplier": 1.5,
                "express_multiplier": 1.5,
                "min_price": 60,
            }
        ],
    )

    # --- Вартість і відстань замовлення ---
    op.add_column("orders", sa.Column("price", sa.Numeric(10, 2), nullable=True))
    op.add_column("orders", sa.Column("distance_km", sa.Float(), nullable=True))

    # --- Рахунки ---
    op.create_table(
        "invoices",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("number", sa.String(length=32), nullable=False),
        sa.Column("order_id", sa.Integer(), nullable=False),
        sa.Column("amount", sa.Numeric(10, 2), nullable=False),
        sa.Column("status", _invoice_status, nullable=False),
        sa.Column("payment_method", _payment_method, nullable=True),
        sa.Column("paid_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("transaction_id", sa.String(length=40), nullable=True),
        sa.Column("card_last4", sa.String(length=4), nullable=True),
        *_timestamps(),
        sa.ForeignKeyConstraint(
            ["order_id"],
            ["orders.id"],
            name=op.f("fk_invoices_order_id_orders"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_invoices")),
    )
    op.create_index(op.f("ix_invoices_number"), "invoices", ["number"], unique=True)
    op.create_index(op.f("ix_invoices_order_id"), "invoices", ["order_id"], unique=True)
    op.create_index(op.f("ix_invoices_status"), "invoices", ["status"], unique=False)

    # --- Підтвердження доставки ---
    op.create_table(
        "delivery_proofs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("order_id", sa.Integer(), nullable=False),
        sa.Column("recipient_name", sa.String(length=160), nullable=False),
        sa.Column("signature_data", sa.Text(), nullable=True),
        sa.Column("photo_data", sa.Text(), nullable=True),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("created_by_id", sa.Integer(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "signature_data IS NOT NULL OR photo_data IS NOT NULL",
            name=op.f("ck_delivery_proofs_proof_has_signature_or_photo"),
        ),
        sa.ForeignKeyConstraint(
            ["order_id"],
            ["orders.id"],
            name=op.f("fk_delivery_proofs_order_id_orders"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"],
            ["users.id"],
            name=op.f("fk_delivery_proofs_created_by_id_users"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_delivery_proofs")),
    )
    op.create_index(
        op.f("ix_delivery_proofs_order_id"), "delivery_proofs", ["order_id"], unique=True
    )

    # --- Сповіщення ---
    op.create_table(
        "notifications",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("order_id", sa.Integer(), nullable=True),
        sa.Column("channel", _notification_channel, nullable=False),
        sa.Column("recipient", sa.String(length=255), nullable=False),
        sa.Column("subject", sa.String(length=200), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("status", _notification_status, nullable=False),
        sa.Column("is_read", sa.Boolean(), server_default="false", nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_notifications_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["order_id"],
            ["orders.id"],
            name=op.f("fk_notifications_order_id_orders"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_notifications")),
    )
    op.create_index(op.f("ix_notifications_user_id"), "notifications", ["user_id"], unique=False)
    op.create_index(
        op.f("ix_notifications_order_id"), "notifications", ["order_id"], unique=False
    )
    op.create_index(
        "ix_notifications_user_id_channel_created_at",
        "notifications",
        ["user_id", "channel", "created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_notifications_user_id_channel_created_at", table_name="notifications")
    op.drop_index(op.f("ix_notifications_order_id"), table_name="notifications")
    op.drop_index(op.f("ix_notifications_user_id"), table_name="notifications")
    op.drop_table("notifications")

    op.drop_index(op.f("ix_delivery_proofs_order_id"), table_name="delivery_proofs")
    op.drop_table("delivery_proofs")

    op.drop_index(op.f("ix_invoices_status"), table_name="invoices")
    op.drop_index(op.f("ix_invoices_order_id"), table_name="invoices")
    op.drop_index(op.f("ix_invoices_number"), table_name="invoices")
    op.drop_table("invoices")

    op.drop_column("orders", "distance_km")
    op.drop_column("orders", "price")
    op.drop_table("tariffs")

    bind = op.get_bind()
    for enum in (notification_status, notification_channel, payment_method, invoice_status):
        enum.drop(bind, checkfirst=True)
