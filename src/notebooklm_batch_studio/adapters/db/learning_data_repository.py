"""Read learning rows for insights and export, and keep feature usage counts (SPEC-031 R21, R22, R24)."""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from notebooklm_batch_studio.adapters.db.base import utc_now
from notebooklm_batch_studio.adapters.db.models import (
    QuizAttemptRecord,
    QuizMistakeRecord,
    ReviewItemRecord,
    StudyProgressRecord,
    UiPreferenceRecord,
)
from notebooklm_batch_studio.adapters.db.usage_models import FeatureUsageRecord
from notebooklm_batch_studio.services.learning_insights import Activity, Attempt

logger = logging.getLogger(__name__)

DEFAULT_GOALS: dict[str, float] = {"weekly_lectures": 5.0, "gain": 15.0}

EXPORT_TABLES = {
    "quiz_attempts": QuizAttemptRecord,
    "quiz_mistakes": QuizMistakeRecord,
    "review_items": ReviewItemRecord,
    "study_progress": StudyProgressRecord,
}


class LearningDataRepository:
    """Learning rows and feature usage for one session."""

    def __init__(self, session: Session) -> None:
        """Bind the repository to a session.

        Args:
            session: SQLAlchemy session.
        """
        self.session = session

    def attempts(self) -> list[Attempt]:
        """Every submitted quiz.

        Returns:
            Attempts.
        """
        rows = self.session.scalars(select(QuizAttemptRecord)).all()
        return [
            Attempt(r.course_code, r.lecture_no, r.quiz_variant, r.score, r.total_questions, r.created_at)
            for r in rows
        ]

    def activity(self) -> list[Activity]:
        """Flashcard reviews and finished study steps.

        Returns:
            Activity rows.
        """
        reviews = self.session.scalars(
            select(ReviewItemRecord).where(ReviewItemRecord.last_reviewed_at.is_not(None))
        )
        steps = self.session.scalars(select(StudyProgressRecord))
        out = [
            Activity(r.course_code, r.lecture_no, r.last_reviewed_at) for r in reviews if r.last_reviewed_at
        ]
        out += [Activity(s.course_code, s.lecture_no, s.done_at) for s in steps if s.done_at]
        return out

    def export_tables(self) -> dict[str, list[dict[str, Any]]]:
        """All rows of the learning tables as plain dicts.

        Returns:
            Table name -> rows.
        """
        tables: dict[str, list[dict[str, Any]]] = {}
        for name, model in EXPORT_TABLES.items():
            cols = [c.name for c in model.__table__.columns]
            tables[name] = [
                {c: getattr(r, c) for c in cols} for r in self.session.scalars(select(model)).all()
            ]
        return tables

    def record_usage(self, counts: dict[str, int]) -> None:
        """Add page usage counts.

        Args:
            counts: Feature name -> times used since the last report.
        """
        now = utc_now()
        for name, n in counts.items():
            row = self.session.get(FeatureUsageRecord, name)
            if row is None:
                self.session.add(FeatureUsageRecord(name=name, count=n, first_used_at=now, last_used_at=now))
            else:
                row.count += n
                row.last_used_at = now
        self.session.commit()

    def usage(self) -> tuple[list[dict[str, Any]], datetime | None]:
        """Every feature's count and last use, and when tracking started.

        Returns:
            (rows sorted by count, tracking start time or None).
        """
        rows = self.session.scalars(
            select(FeatureUsageRecord).order_by(FeatureUsageRecord.count.desc())
        ).all()
        since = self.session.scalar(select(func.min(FeatureUsageRecord.first_used_at)))
        data = [{"name": r.name, "count": r.count, "last_used_at": r.last_used_at} for r in rows]
        return data, since

    def goals(self) -> dict[str, float]:
        """Learning goals saved by the user (SPEC-032 R26), with defaults.

        Returns:
            `{"weekly_lectures": n, "gain": points}`.
        """
        out = dict(DEFAULT_GOALS)
        for key in DEFAULT_GOALS:
            row = self.session.get(UiPreferenceRecord, f"goal.{key}")
            if row is not None:
                try:
                    out[key] = float(row.value)
                except ValueError:
                    logger.warning("Ignoring invalid goal %s", key)
        return out

    def save_goals(self, goals: dict[str, float]) -> None:
        """Store learning goals.

        Args:
            goals: Subset of `{"weekly_lectures", "gain"}`.
        """
        now = utc_now()
        for key, value in goals.items():
            row = self.session.get(UiPreferenceRecord, f"goal.{key}")
            if row is None:
                self.session.add(UiPreferenceRecord(key=f"goal.{key}", value=str(value), updated_at=now))
            else:
                row.value, row.updated_at = str(value), now
        self.session.commit()
