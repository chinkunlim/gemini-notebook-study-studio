"""ORM table for Idempotency-Key replays (SPEC-032 R6): shared by every server process, kept 10 minutes."""

from __future__ import annotations

import logging
from datetime import datetime

from sqlalchemy import Integer, LargeBinary, String
from sqlalchemy.orm import Mapped, mapped_column

from notebooklm_batch_studio.adapters.db.base import Base, UTCDateTime, utc_now

logger = logging.getLogger(__name__)


class IdempotencyRecord(Base):
    """The first answer to one (method, path, Idempotency-Key) (table `idempotency_keys`).

    Attributes:
        slot: `METHOD path key` (primary key).
        body_hash: SHA-256 of the request body; another body with the same key is refused.
        status: Response status code.
        media_type: Response content type.
        body: Response body (at most 1 MB).
        created_at: When it was stored (UTC); rows older than 10 minutes are ignored and removed.
    """

    __tablename__ = "idempotency_keys"

    slot: Mapped[str] = mapped_column(String(320), primary_key=True)
    body_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[int] = mapped_column(Integer, nullable=False)
    media_type: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    body: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
