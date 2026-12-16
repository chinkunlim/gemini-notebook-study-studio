"""Store and read focus rounds from the ESP32 Companion (table `focus_sessions`, SPEC-044)."""

from __future__ import annotations

import logging
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from notebooklm_batch_studio.adapters.db.focus_models import FocusSessionRecord
from notebooklm_batch_studio.services.focus_log import FocusSession

logger = logging.getLogger(__name__)


class FocusRepository:
    """Focus rounds for one session."""

    def __init__(self, session: Session) -> None:
        """Bind the repository to a session.

        Args:
            session: SQLAlchemy session.
        """
        self.session = session

    def add(self, key: str, focus: FocusSession) -> bool:
        """Store a round unless its key is already stored.

        Args:
            key: De-duplication key.
            focus: The round.

        Returns:
            True when a row was added, False for a repeated key.
        """
        if (
            self.session.scalar(select(FocusSessionRecord.id).where(FocusSessionRecord.key == key))
            is not None
        ):
            return False
        self.session.add(
            FocusSessionRecord(
                key=key,
                source=focus.source,
                course_code=focus.course_code,
                minutes=focus.minutes,
                ended_at=focus.ended_at,
            )
        )
        try:
            self.session.commit()
        except IntegrityError:  # the same key arrived twice at once
            self.session.rollback()
            logger.info("Focus round key already stored by a concurrent request")
            return False
        return True

    def sessions_since(self, since: datetime) -> list[FocusSession]:
        """Rounds that ended at or after `since`.

        Args:
            since: Lower bound (aware datetime).

        Returns:
            Rounds, oldest first.
        """
        rows = self.session.scalars(
            select(FocusSessionRecord)
            .where(FocusSessionRecord.ended_at >= since)
            .order_by(FocusSessionRecord.ended_at)
        ).all()
        return [FocusSession(r.source, r.minutes, r.ended_at, r.course_code) for r in rows]
