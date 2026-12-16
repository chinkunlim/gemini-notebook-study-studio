"""add focus_sessions (focus rounds finished on the ESP32 Companion, SPEC-044)

Revision ID: a1b2c3d4e5f6
Revises: f2a3b4c5d6e7
Create Date: 2026-12-16 00:00:00.000000
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision: str = "a1b2c3d4e5f6"
down_revision: str | None = "f2a3b4c5d6e7"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    """Create `focus_sessions` with a unique key and an index on `ended_at`."""
    op.create_table(
        "focus_sessions",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("key", sa.String(length=64), nullable=False, unique=True),
        sa.Column("source", sa.String(length=16), nullable=False),
        sa.Column("course_code", sa.String(length=64), nullable=True),
        sa.Column("minutes", sa.Integer(), nullable=False),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_focus_sessions_ended_at", "focus_sessions", ["ended_at"])


def downgrade() -> None:
    """Drop `focus_sessions`."""
    op.drop_index("ix_focus_sessions_ended_at", table_name="focus_sessions")
    op.drop_table("focus_sessions")
