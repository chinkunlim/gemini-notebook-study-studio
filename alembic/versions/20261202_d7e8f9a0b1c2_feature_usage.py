"""add feature_usage (local page action counts, SPEC-031 R22)

Revision ID: d7e8f9a0b1c2
Revises: c4d5e6f7a8b9
Create Date: 2026-12-02 00:00:00.000000
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision: str = "d7e8f9a0b1c2"
down_revision: str | None = "c4d5e6f7a8b9"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    """Create `feature_usage`."""
    op.create_table(
        "feature_usage",
        sa.Column("name", sa.String(length=100), primary_key=True),
        sa.Column("count", sa.Integer(), nullable=False),
        sa.Column("first_used_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    """Drop `feature_usage`."""
    op.drop_table("feature_usage")
