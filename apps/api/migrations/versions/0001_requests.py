"""Minimal request lifecycle. No submitted content stored."""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None


def upgrade() -> None:
    op.create_table(
        "analysis_requests",
        sa.Column("id", sa.Uuid, primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("status", sa.String(16), nullable=False, server_default="queued"),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("expires_at > created_at", name="valid_expiry"),
        sa.CheckConstraint("kind IN ('text','url','image','audio','video')", name="valid_kind"),
        sa.CheckConstraint(
            "status IN ('queued','running','completed','failed','cancelled')", name="valid_status"
        ),
    )
    op.create_index("ix_requests_expiry", "analysis_requests", ["expires_at"])


def downgrade() -> None:
    op.drop_table("analysis_requests")
