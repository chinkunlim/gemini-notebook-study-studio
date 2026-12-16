"""ORM table for focus rounds finished on the ESP32 Companion (SPEC-044 R1)."""

from __future__ import annotations

import logging
from datetime import datetime

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from notebooklm_batch_studio.adapters.db.base import Base, UTCDateTime, utc_now

logger = logging.getLogger(__name__)


class FocusSessionRecord(Base):
    """One finished focus round (table `focus_sessions`).

    Attributes:
        id: Row id.
        key: De-duplication key sent by the client; a retried round reuses it (unique).
        source: Where the round ran (`esp32`).
        course_code: Course that was active, if known.
        minutes: Length of the round in minutes.
        ended_at: When the round finished (UTC).
        created_at: When the row was stored (UTC).
    """

    __tablename__ = "focus_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    key: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    source: Mapped[str] = mapped_column(String(16), nullable=False)
    course_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    ended_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
