"""Store bounded screenshot bytes with the request until processing finishes."""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"


def upgrade() -> None:
    op.add_column("analysis_requests", sa.Column("image_bytes", sa.LargeBinary()))
    op.create_check_constraint(
        "bounded_image",
        "analysis_requests",
        "image_bytes IS NULL OR (kind='image' AND owner_hash IS NOT NULL "
        "AND octet_length(image_bytes) BETWEEN 1 AND 4194304)",
    )


def downgrade() -> None:
    # Older workers cannot serve private image requests. Preserve legacy metadata-only rows.
    op.execute("DELETE FROM analysis_requests WHERE kind='image' AND owner_hash IS NOT NULL")
    op.drop_constraint("bounded_image", "analysis_requests")
    op.drop_column("analysis_requests", "image_bytes")
