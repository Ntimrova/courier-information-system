"""Кур'єри та доставка: профіль кур'єра, призначення, геокоординати.

Revision ID: 0002_courier_delivery
Revises: 0001_initial_schema
Create Date: 2026-11-16
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0002_courier_delivery"
down_revision: str | None = "0001_initial_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

vehicle_type = postgresql.ENUM("ON_FOOT", "BIKE", "MOPED", "CAR", name="vehicle_type")
_vehicle_type = postgresql.ENUM(name="vehicle_type", create_type=False)


def upgrade() -> None:
    bind = op.get_bind()
    vehicle_type.create(bind, checkfirst=True)

    op.create_table(
        "courier_profiles",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("vehicle_type", _vehicle_type, nullable=False),
        sa.Column("work_zone", sa.String(length=160), nullable=False),
        sa.Column("shift_start", sa.Time(), nullable=False),
        sa.Column("shift_end", sa.Time(), nullable=False),
        sa.Column("max_daily_orders", sa.Integer(), nullable=False, server_default="20"),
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
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_courier_profiles_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_courier_profiles")),
    )
    op.create_index(
        op.f("ix_courier_profiles_user_id"), "courier_profiles", ["user_id"], unique=True
    )

    op.add_column("orders", sa.Column("courier_id", sa.Integer(), nullable=True))
    op.add_column("orders", sa.Column("pickup_lat", sa.Float(), nullable=True))
    op.add_column("orders", sa.Column("pickup_lng", sa.Float(), nullable=True))
    op.add_column("orders", sa.Column("delivery_lat", sa.Float(), nullable=True))
    op.add_column("orders", sa.Column("delivery_lng", sa.Float(), nullable=True))
    op.create_foreign_key(
        op.f("fk_orders_courier_id_users"),
        "orders",
        "users",
        ["courier_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index(
        "ix_orders_courier_id_status", "orders", ["courier_id", "status"], unique=False
    )
    op.create_index(op.f("ix_orders_courier_id"), "orders", ["courier_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_orders_courier_id"), table_name="orders")
    op.drop_index("ix_orders_courier_id_status", table_name="orders")
    op.drop_constraint(op.f("fk_orders_courier_id_users"), "orders", type_="foreignkey")
    op.drop_column("orders", "delivery_lng")
    op.drop_column("orders", "delivery_lat")
    op.drop_column("orders", "pickup_lng")
    op.drop_column("orders", "pickup_lat")
    op.drop_column("orders", "courier_id")

    op.drop_index(op.f("ix_courier_profiles_user_id"), table_name="courier_profiles")
    op.drop_table("courier_profiles")

    bind = op.get_bind()
    vehicle_type.drop(bind, checkfirst=True)
