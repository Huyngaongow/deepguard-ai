"""Durable workflow metadata, event history and current agent output."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0003"
down_revision = "0002"
TABLE = "analysis_requests"


def upgrade() -> None:
    op.add_column(TABLE, sa.Column("attempt", sa.SmallInteger, nullable=False, server_default="0"))
    op.add_column(
        TABLE,
        sa.Column(
            "available_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
    )
    op.add_column(TABLE, sa.Column("events", JSONB, nullable=False, server_default="[]"))
    op.add_column(TABLE, sa.Column("result", JSONB))
    op.create_check_constraint("nonnegative_attempt", TABLE, "attempt >= 0")
    op.create_check_constraint("workflow_events_array", TABLE, "jsonb_typeof(events)='array'")
    op.create_check_constraint(
        "result_only_on_completion", TABLE, "result IS NULL OR status='completed'"
    )
    op.create_index(
        "ix_requests_pending",
        TABLE,
        ["available_at", "created_at"],
        postgresql_where=sa.text("status IN ('queued','running')"),
    )


def downgrade() -> None:
    op.drop_index("ix_requests_pending", table_name=TABLE)
    for name in ("result_only_on_completion", "workflow_events_array", "nonnegative_attempt"):
        op.drop_constraint(name, TABLE)
    for column in ("result", "events", "available_at", "attempt"):
        op.drop_column(TABLE, column)
