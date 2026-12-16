"""Focus rounds finished on the ESP32 Companion: validate, store once per key and summarise (SPEC-044).

The bridge on the Mac posts one record per finished focus round. Rounds are counted once per `key`, so a
retried request does not double the minutes. "Today" and the 7 days are local days of this computer.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any, Protocol

from notebooklm_batch_studio.domain.exceptions import InvalidInputError

logger = logging.getLogger(__name__)

SOURCES = frozenset({"esp32"})
MIN_MINUTES, MAX_MINUTES = 1, 180
DAYS = 7
KEY_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


@dataclass(frozen=True)
class FocusSession:
    """One stored focus round.

    Attributes:
        source: Where it ran (`esp32`).
        minutes: Length in minutes.
        ended_at: When it finished (UTC).
        course_code: Active course, if known.
    """

    source: str
    minutes: int
    ended_at: datetime
    course_code: str | None = None


class FocusRepoProtocol(Protocol):
    """Storage the focus log needs."""

    def add(self, key: str, session: FocusSession) -> bool:
        """Store a round unless the key exists.

        Args:
            key: De-duplication key.
            session: The round.

        Returns:
            True when a row was added.
        """
        ...

    def sessions_since(self, since: datetime) -> list[FocusSession]:
        """Rounds that ended at or after `since`.

        Args:
            since: Lower bound (aware datetime).

        Returns:
            Rounds, oldest first.
        """
        ...


def _validated(body: dict[str, Any]) -> tuple[str, str, int, str | None]:
    """Check a record and return its fields.

    Args:
        body: `key`, `source`, `minutes` and optional `course_code`.

    Returns:
        (key, source, minutes, course_code).

    Raises:
        InvalidInputError: A field is missing or out of range.
    """
    key, source, minutes = body.get("key"), body.get("source"), body.get("minutes")
    if not isinstance(key, str) or not KEY_RE.match(key):
        raise InvalidInputError("專注紀錄的 key 只能是 1–64 個英數字、- 或 _。")
    if source not in SOURCES:
        raise InvalidInputError("專注紀錄的來源目前只接受 esp32。")
    if isinstance(minutes, bool) or not isinstance(minutes, int) or not MIN_MINUTES <= minutes <= MAX_MINUTES:
        raise InvalidInputError(f"專注分鐘數要在 {MIN_MINUTES}–{MAX_MINUTES} 之間。")
    course = body.get("course_code")
    return key, source, minutes, (str(course)[:64] if course else None)


def record_session(
    repo: FocusRepoProtocol, body: dict[str, Any], ended_at: datetime | None = None
) -> dict[str, bool]:
    """Store one finished focus round (SPEC-044 R2).

    Args:
        repo: Focus storage.
        body: `key`, `source`, `minutes`, optional `course_code`.
        ended_at: When it finished (aware); now when omitted.

    Returns:
        `{"recorded": True}` for a new key, `{"recorded": False}` for a repeated one.

    Raises:
        InvalidInputError: Invalid fields.
    """
    key, source, minutes, course = _validated(body)
    session = FocusSession(source, minutes, ended_at or datetime.now(UTC), course)
    added = repo.add(key, session)
    logger.info("Focus round from %s: %d min (%s)", source, minutes, "stored" if added else "duplicate key")
    return {"recorded": added}


def summary_payload(repo: FocusRepoProtocol, now: datetime | None = None) -> dict[str, Any]:
    """Today, the last 7 days and minutes per day, in local days (SPEC-044 R3).

    Args:
        repo: Focus storage.
        now: Current time (aware); this computer's local time when omitted.

    Returns:
        `{"today": {minutes, rounds}, "week": {minutes, rounds}, "days": [{date, minutes}] * 7}`.
    """
    local_now = now or datetime.now().astimezone()
    tz = local_now.tzinfo
    first_day = local_now.date() - timedelta(days=DAYS - 1)
    start = datetime(first_day.year, first_day.month, first_day.day, tzinfo=tz)
    per_day = {first_day + timedelta(days=i): [0, 0] for i in range(DAYS)}
    for s in repo.sessions_since(start):
        slot = per_day.get(s.ended_at.astimezone(tz).date())
        if slot is not None:
            slot[0] += s.minutes
            slot[1] += 1
    today = per_day[local_now.date()]
    return {
        "today": {"minutes": today[0], "rounds": today[1]},
        "week": {
            "minutes": sum(v[0] for v in per_day.values()),
            "rounds": sum(v[1] for v in per_day.values()),
        },
        "days": [{"date": d.isoformat(), "minutes": v[0]} for d, v in per_day.items()],
    }
