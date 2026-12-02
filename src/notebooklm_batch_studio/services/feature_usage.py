"""Local feature usage counts and "unused for 30 days" suggestions (SPEC-031 R22, R29).

The page reports which page actions (`data-on-*` function names) and views were used; only names,
counts and times are stored, in the local database — never content, never sent anywhere.
Suggestions start only after 30 days of tracking, and hiding a feature is always the user's choice.
"""

from __future__ import annotations

import logging
import re
from datetime import UTC, datetime, timedelta
from typing import Any

logger = logging.getLogger(__name__)

IDLE_DAYS = 30
NAME_RE = re.compile(r"^((view|tool):)?[A-Za-z_$][\w$-]{0,80}$")


def valid_names(counts: dict[str, Any]) -> dict[str, int]:
    """Keep well-formed feature names with positive integer counts (max 1000 per report).

    Args:
        counts: Name -> count as sent by the page.

    Returns:
        Clean name -> count.
    """
    clean: dict[str, int] = {}
    for name, n in counts.items():
        if isinstance(name, str) and NAME_RE.match(name) and isinstance(n, int) and 0 < n <= 1000:
            clean[name] = n
    return clean


def unused_features(
    last_used: dict[str, datetime], tracking_since: datetime | None, now: datetime | None = None
) -> list[dict[str, Any]]:
    """Features not used for IDLE_DAYS days, once tracking has run that long.

    Args:
        last_used: Feature name -> last time used.
        tracking_since: When usage tracking started (None = not started).
        now: Current time.

    Returns:
        `[{"name", "last_used", "idle_days"}]`, longest idle first; empty during the first 30 days.
    """
    now = now or datetime.now(UTC)
    if tracking_since is None or now - _aware(tracking_since) < timedelta(days=IDLE_DAYS):
        return []
    rows = []
    for name, at in last_used.items():
        idle = (now - _aware(at)).days
        if idle >= IDLE_DAYS:
            rows.append({"name": name, "last_used": _aware(at).isoformat(), "idle_days": idle})
    return sorted(rows, key=lambda r: -int(r["idle_days"]))


def _aware(at: datetime) -> datetime:
    """Treat naive timestamps as UTC.

    Args:
        at: Timestamp.

    Returns:
        Timezone-aware timestamp.
    """
    return at if at.tzinfo else at.replace(tzinfo=UTC)


def usage_review(
    known: dict[str, list[str]], used: dict[str, tuple[int, datetime]], days: int, now: datetime | None = None
) -> dict[str, list[dict[str, Any]]]:
    """Which known features were never used, or not used for `days` days (SPEC-033 R12).

    Args:
        known: Kind (`view`, `tool`, `action`) -> every feature name of that kind in the code.
        used: Recorded name (`view:x`, `tool:x` or an action name) -> (count, last used).
        days: Idle threshold.
        now: Current time.

    Returns:
        Kind -> `[{"name", "count", "idle_days"}]` for features never used (`idle_days` None) or idle
        at least `days` days, never-used first.
    """
    now = now or datetime.now(UTC)
    out: dict[str, list[dict[str, Any]]] = {}
    for kind, names in known.items():
        rows = []
        for name in names:
            key = name if kind == "action" else f"{kind}:{name}"
            count, last = used.get(key, (0, None))
            idle = None if last is None else (now - _aware(last)).days
            if idle is None or idle >= days:
                rows.append({"name": name, "count": count, "idle_days": idle})
        out[kind] = sorted(
            rows, key=lambda r: (r["idle_days"] is not None, -(r["idle_days"] or 0), r["name"])
        )
    return out
