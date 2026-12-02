"""ORM table for local feature usage counts (SPEC-031 R22): names, counts and times only."""

from __future__ import annotations

import logging
from datetime import datetime

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from notebooklm_batch_studio.adapters.db.base import Base, UTCDateTime, utc_now

logger = logging.getLogger(__name__)


class FeatureUsageRecord(Base):
    """How often one page action or view was used (table `feature_usage`).

    Attributes:
        name: Action function name or `view:<page>` (primary key).
        count: Times used.
        first_used_at: First time it was seen (UTC); the earliest one marks when tracking started.
        last_used_at: Last time it was used (UTC).
    """

    __tablename__ = "feature_usage"

    name: Mapped[str] = mapped_column(String(100), primary_key=True)
    count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    first_used_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    last_used_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
