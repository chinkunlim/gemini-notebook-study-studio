"""Declarative base shared by every ORM model, plus the UTC timestamp column type and default."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import DateTime
from sqlalchemy.engine import Dialect
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.types import TypeDecorator

logger = logging.getLogger(__name__)


class Base(DeclarativeBase):
    """Base class for ORM models; `Base.metadata` is what Alembic compares against."""


class UTCDateTime(TypeDecorator[datetime]):
    """Timestamp column that always stores UTC and always reads back a timezone-aware UTC value.

    SQLite drops the time zone, so values used to come back naive and mixed with aware ones
    (SPEC-032 R22). Naive input is taken as UTC; other zones are converted to UTC before saving.
    """

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        """Convert to UTC before saving.

        Args:
            value: Datetime to store.
            dialect: SQLAlchemy dialect (unused).

        Returns:
            UTC datetime or None.
        """
        if value is None:
            return None
        return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)

    def process_result_value(self, value: Any, dialect: Dialect) -> datetime | None:
        """Attach UTC to values read back.

        Args:
            value: Stored value.
            dialect: SQLAlchemy dialect (unused).

        Returns:
            Timezone-aware UTC datetime or None.
        """
        if not isinstance(value, datetime):
            return None
        return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


_DT = UTCDateTime()


def utc_now() -> datetime:
    """Return the current time in UTC (default for timestamp columns).

    Returns:
        Timezone-aware UTC datetime.
    """
    return datetime.now(timezone.utc)
