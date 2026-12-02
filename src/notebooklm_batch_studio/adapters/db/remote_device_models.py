"""ORM table for signed-in remote devices (SPEC-033 R9).

A phone or tablet that opens the page once with `?token=` gets its own random session; only the
SHA-256 of that session is stored, so the database never holds a value that grants access.
"""

from __future__ import annotations

import logging
from datetime import datetime

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from notebooklm_batch_studio.adapters.db.base import Base, UTCDateTime, utc_now

logger = logging.getLogger(__name__)


class RemoteDeviceRecord(Base):
    """One signed-in device (table `remote_devices`).

    Attributes:
        id: Short public id shown in the device list.
        session_hash: SHA-256 hex of the session cookie value.
        label: Device description from its User-Agent (e.g. "iPhone · Safari").
        created_at: First sign-in (UTC).
        last_seen_at: Last request (UTC, updated at most every 5 minutes).
        revoked_at: When it was revoked (UTC); None while active.
    """

    __tablename__ = "remote_devices"

    id: Mapped[str] = mapped_column(String(16), primary_key=True)
    session_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    label: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    last_seen_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    revoked_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
