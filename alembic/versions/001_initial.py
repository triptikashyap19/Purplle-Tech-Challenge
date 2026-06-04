"""initial"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "events",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("event_id", sa.Uuid(), nullable=False),
        sa.Column("store_id", sa.String(64), nullable=False),
        sa.Column("camera_id", sa.String(64), nullable=False),
        sa.Column("visitor_id", sa.String(64), nullable=False),
        sa.Column("event_type", sa.String(32), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("zone_id", sa.String(64), nullable=True),
        sa.Column("dwell_ms", sa.Integer(), server_default="0"),
        sa.Column("is_staff", sa.Boolean(), server_default="false"),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("event_metadata", sa.JSON(), server_default="{}"),
        sa.Column("ingested_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("event_id", name="uq_events_event_id"),
    )
    op.create_index("ix_events_store_timestamp", "events", ["store_id", "timestamp"])
    op.create_index("ix_events_store_visitor", "events", ["store_id", "visitor_id"])
    op.create_index("ix_events_store_type", "events", ["store_id", "event_type"])
    op.create_table(
        "pos_transactions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("store_id", sa.String(64), nullable=False),
        sa.Column("transaction_id", sa.String(64), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("basket_value_inr", sa.Float(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("transaction_id", name="uq_pos_transaction_id"),
    )
    op.create_index("ix_pos_store_timestamp", "pos_transactions", ["store_id", "timestamp"])
    op.create_table(
        "daily_metric_snapshots",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("store_id", sa.String(64), nullable=False),
        sa.Column("snapshot_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("conversion_rate", sa.Float(), server_default="0"),
        sa.Column("unique_visitors", sa.Integer(), server_default="0"),
        sa.Column("avg_queue_depth", sa.Float(), server_default="0"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_daily_store_date", "daily_metric_snapshots", ["store_id", "snapshot_date"])


def downgrade() -> None:
    op.drop_table("daily_metric_snapshots")
    op.drop_table("pos_transactions")
    op.drop_table("events")
