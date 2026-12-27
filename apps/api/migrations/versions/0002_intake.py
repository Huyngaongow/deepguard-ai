"""Add private request payloads, retaining legacy metadata-only rows."""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"


def upgrade() -> None:
    op.add_column("analysis_requests", sa.Column("owner_hash", sa.LargeBinary()))
    op.add_column("analysis_requests", sa.Column("retry_key", sa.Uuid()))
    op.add_column("analysis_requests", sa.Column("content", sa.Text()))
    op.create_unique_constraint("uq_owner_retry", "analysis_requests", ["owner_hash", "retry_key"])
    op.create_check_constraint(
        "valid_intake",
        "analysis_requests",
        """(owner_hash IS NULL AND retry_key IS NULL AND content IS NULL)
        OR (owner_hash IS NOT NULL AND octet_length(owner_hash)=32
        AND retry_key IS NOT NULL AND content IS NOT NULL
        AND char_length(content) BETWEEN 1 AND 10000)""",
    )


def downgrade() -> None:
    op.drop_constraint("valid_intake", "analysis_requests")
    op.drop_constraint("uq_owner_retry", "analysis_requests")
    for column in ("content", "retry_key", "owner_hash"):
        op.drop_column("analysis_requests", column)
