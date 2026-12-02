"""Persistence for remote device sessions (SPEC-033 R9)."""

from __future__ import annotations

import hashlib
import logging
import secrets
from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from notebooklm_batch_studio.adapters.db.base import utc_now
from notebooklm_batch_studio.adapters.db.remote_device_models import RemoteDeviceRecord

logger = logging.getLogger(__name__)

TOUCH_EVERY = timedelta(minutes=5)
IDLE_LIMIT = timedelta(days=30)  # a device unused this long must sign in again (SPEC-034 R5)
PURGE_AFTER = timedelta(days=90)  # revoked or expired records are removed after this long


def session_hash(raw: str) -> str:
    """SHA-256 of a session value.

    Args:
        raw: Cookie value.

    Returns:
        Hex digest.
    """
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _row(rec: RemoteDeviceRecord) -> dict[str, Any]:
    """Public fields of one device.

    Args:
        rec: Stored device.

    Returns:
        Dict without the session hash.
    """
    return {
        "id": rec.id,
        "label": rec.label,
        "created_at": rec.created_at.isoformat(),
        "last_seen_at": rec.last_seen_at.isoformat(),
        "revoked": rec.revoked_at is not None,
        "expired": rec.revoked_at is None and utc_now() - rec.last_seen_at > IDLE_LIMIT,
    }


class RemoteDeviceRepository:
    """Create, look up, list and revoke device sessions; one short DB session per call."""

    def __init__(self, session_factory: Callable[[], Session]) -> None:
        """Keep the session factory.

        Args:
            session_factory: SQLAlchemy session factory.
        """
        self.session_factory = session_factory

    def create(self, label: str) -> tuple[str, str]:
        """Register a device.

        Args:
            label: Device description.

        Returns:
            (device id, raw session value for the cookie).
        """
        raw = secrets.token_urlsafe(32)
        device_id = secrets.token_hex(6)
        with self.session_factory() as db:
            db.add(RemoteDeviceRecord(id=device_id, session_hash=session_hash(raw), label=label[:120]))
            db.commit()
        logger.info("Remote device signed in id=%s label=%s", device_id, label[:60])
        return device_id, raw

    def active_id(self, raw: str, now: datetime | None = None) -> str | None:
        """Id of the active device holding this session, touching its last-seen time.

        Args:
            raw: Cookie value.
            now: Current time (tests pass one).

        Returns:
            Device id, or None when unknown, revoked, or unused for 30 days.
        """
        now = now or utc_now()
        with self.session_factory() as db:
            rec = db.scalar(
                select(RemoteDeviceRecord).where(RemoteDeviceRecord.session_hash == session_hash(raw))
            )
            if rec is None or rec.revoked_at is not None:
                return None
            if now - rec.last_seen_at > IDLE_LIMIT:
                logger.info("Remote device session expired id=%s", rec.id)
                return None
            if now - rec.last_seen_at > TOUCH_EVERY:
                rec.last_seen_at = now
                db.commit()
            return rec.id

    def list(self) -> list[dict[str, Any]]:
        """All devices, most recently seen first.

        Returns:
            Device dicts.
        """
        with self.session_factory() as db:
            recs = db.scalars(select(RemoteDeviceRecord).order_by(RemoteDeviceRecord.last_seen_at.desc()))
            return [_row(r) for r in recs]

    def revoke(self, device_id: str) -> bool:
        """Revoke one device.

        Args:
            device_id: Device id.

        Returns:
            True when an active device was revoked.
        """
        with self.session_factory() as db:
            rec = db.get(RemoteDeviceRecord, device_id)
            if rec is None or rec.revoked_at is not None:
                return False
            rec.revoked_at = utc_now()
            db.commit()
        logger.info("Remote device revoked id=%s", device_id)
        return True

    def purge(self, now: datetime | None = None) -> int:
        """Remove records revoked, or unused past the idle limit, more than 90 days ago.

        Args:
            now: Current time (tests pass one).

        Returns:
            Number of removed records.
        """
        old = (now or utc_now()) - PURGE_AFTER
        stale_rule = or_(
            RemoteDeviceRecord.revoked_at < old, RemoteDeviceRecord.last_seen_at < old - IDLE_LIMIT
        )
        with self.session_factory() as db:
            stale = db.scalars(select(RemoteDeviceRecord).where(stale_rule)).all()
            for rec in stale:
                db.delete(rec)
            db.commit()
        if stale:
            logger.info("Purged %d old remote device records", len(stale))
        return len(stale)
