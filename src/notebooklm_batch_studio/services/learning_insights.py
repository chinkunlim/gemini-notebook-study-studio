"""Learning insights: lectures studied per week, second-attempt quiz gain, study streak (SPEC-031 R21).

Pure functions over plain rows, so the numbers are easy to test and the same for HTTP, MCP and web.
"""

from __future__ import annotations

import logging
from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Any

logger = logging.getLogger(__name__)

WEEKS = 4


@dataclass(frozen=True)
class Attempt:
    """One submitted quiz."""

    course_code: str
    lecture_no: int | None
    variant: str
    score: int
    total: int
    at: datetime


@dataclass(frozen=True)
class Activity:
    """Any other study action on a lecture (a flashcard review, a finished step)."""

    course_code: str
    lecture_no: int | None
    at: datetime


def _aware(at: datetime) -> datetime:
    """Treat naive timestamps as UTC.

    Args:
        at: Timestamp.

    Returns:
        Timezone-aware timestamp.
    """
    return at if at.tzinfo else at.replace(tzinfo=UTC)


def _weekly_lectures(events: list[Activity], now: datetime) -> list[dict[str, Any]]:
    """Distinct lectures with any activity in each of the last WEEKS weeks (oldest first).

    Args:
        events: All activity.
        now: Current time.

    Returns:
        `[{"week_start": iso, "lectures": n}, ...]`.
    """
    out = []
    for back in range(WEEKS - 1, -1, -1):
        end = now - timedelta(days=7 * back)
        start = end - timedelta(days=7)
        seen = {(e.course_code, e.lecture_no) for e in events if start < _aware(e.at) <= end and e.lecture_no}
        out.append({"week_start": start.astimezone().date().isoformat(), "lectures": len(seen)})
    return out


def _second_attempt_gain(attempts: list[Attempt]) -> dict[str, Any]:
    """Average change in percent between the first and second attempt of the same quiz.

    Args:
        attempts: Submitted quizzes.

    Returns:
        `{"pairs": n, "average_points": float | None, "by_lecture": [...]}`.
    """
    groups: dict[tuple[str, int | None, str], list[Attempt]] = defaultdict(list)
    for a in attempts:
        if a.total:
            groups[(a.course_code, a.lecture_no, a.variant)].append(a)
    rows: list[dict[str, Any]] = []
    for (code, lecture, variant), items in groups.items():
        if len(items) < 2:
            continue
        first, second = sorted(items, key=lambda a: _aware(a.at))[:2]
        gain = 100 * second.score / second.total - 100 * first.score / first.total
        rows.append(
            {"course_code": code, "lecture_no": lecture, "variant": variant, "points": round(gain, 1)}
        )
    avg = round(sum(float(r["points"]) for r in rows) / len(rows), 1) if rows else None
    return {"pairs": len(rows), "average_points": avg, "by_lecture": rows}


def _streak(days: set[date], today: date) -> int:
    """Consecutive days with activity, ending today (or yesterday when today has none yet).

    Args:
        days: Days with any activity.
        today: Today's date.

    Returns:
        Streak length in days.
    """
    day = today if today in days else today - timedelta(days=1)
    n = 0
    while day in days:
        n += 1
        day -= timedelta(days=1)
    return n


def compute_insights(
    attempts: list[Attempt], activity: list[Activity], now: datetime | None = None
) -> dict[str, Any]:
    """Compute the learning insights shown on 學習紀錄 and returned by `get_insights`.

    Args:
        attempts: Submitted quizzes.
        activity: Other study actions (reviews, finished steps).
        now: Current time (tests pass a fixed one).

    Returns:
        `weekly_reviewed_lectures`, `second_attempt_gain`, `streak_days`, `quiz_attempts`.
    """
    now = _aware(now or datetime.now(UTC))
    events = activity + [Activity(a.course_code, a.lecture_no, a.at) for a in attempts]
    local_days = {_aware(e.at).astimezone().date() for e in events}
    result = {
        "weekly_reviewed_lectures": _weekly_lectures(events, now),
        "second_attempt_gain": _second_attempt_gain(attempts),
        "streak_days": _streak(local_days, now.astimezone().date()),
        "quiz_attempts": len(attempts),
    }
    logger.info("Insights computed attempts=%d activity=%d", len(attempts), len(activity))
    return result
