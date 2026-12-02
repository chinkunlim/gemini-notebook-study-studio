"""One place that turns the learning-data services into payloads for HTTP, MCP and the web page
(SPEC-031 R13, R21–R24, R29), so the three entry points always answer the same thing."""

from __future__ import annotations

import logging
from typing import Any, Protocol

from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.domain.exceptions import InvalidInputError
from notebooklm_batch_studio.services.data_retention import RETENTION_DAYS, list_expired, purge_expired
from notebooklm_batch_studio.services.db_health import check_database
from notebooklm_batch_studio.services.feature_usage import IDLE_DAYS, unused_features, valid_names
from notebooklm_batch_studio.services.learning_export import build_export_zip
from notebooklm_batch_studio.services.learning_insights import Activity, Attempt, compute_insights

logger = logging.getLogger(__name__)


class LearningDataRepoProtocol(Protocol):
    """What the payload builders need from the database (implemented by LearningDataRepository)."""

    def attempts(self) -> list[Attempt]:
        """Every submitted quiz.

        Returns:
            Attempts.
        """
        ...

    def activity(self) -> list[Activity]:
        """Reviews and finished steps.

        Returns:
            Activity rows.
        """
        ...

    def export_tables(self) -> dict[str, list[dict[str, Any]]]:
        """Learning tables as rows.

        Returns:
            Table name -> rows.
        """
        ...

    def record_usage(self, counts: dict[str, int]) -> None:
        """Add usage counts.

        Args:
            counts: Feature name -> count.
        """
        ...

    def goals(self) -> dict[str, float]:
        """Saved learning goals with defaults.

        Returns:
            Goal name -> value.
        """
        ...

    def save_goals(self, goals: dict[str, float]) -> None:
        """Store learning goals.

        Args:
            goals: Goal name -> value.
        """
        ...

    def usage(self) -> tuple[list[dict[str, Any]], Any]:
        """Usage rows and tracking start.

        Returns:
            (rows, tracking start or None).
        """
        ...


def insights_payload(repo: LearningDataRepoProtocol) -> dict[str, Any]:
    """Learning insights (R21) with the user's goals and how far this week is (SPEC-032 R26).

    Args:
        repo: Learning data repository.

    Returns:
        Insights dictionary plus `goals` and `progress` (0–100 %, None when there is no data yet).
    """
    out = compute_insights(repo.attempts(), repo.activity())
    goals = repo.goals()
    week = out["weekly_reviewed_lectures"][-1]["lectures"] if out["weekly_reviewed_lectures"] else 0
    gain = out["second_attempt_gain"]["average_points"]
    out["goals"] = goals
    out["progress"] = {
        "weekly_lectures": _percent(week, goals["weekly_lectures"]),
        "gain": _percent(gain, goals["gain"]),
    }
    return out


def _percent(value: float | None, goal: float) -> int | None:
    """Progress towards a goal, 0–100 %.

    Args:
        value: Measured value (None when there is no data yet).
        goal: Target value.

    Returns:
        Percent, or None without data.
    """
    if value is None or not goal:
        return None
    return max(0, min(100, round(100 * value / goal)))


def goals_payload(
    repo: LearningDataRepoProtocol, weekly_lectures: float | None, gain: float | None
) -> dict[str, Any]:
    """Save learning goals (only the values given) and return the updated insights.

    Args:
        repo: Learning data repository.
        weekly_lectures: Lectures per week (1–50).
        gain: Points of improvement on the second attempt (1–100).

    Returns:
        Insights with the new goals.

    Raises:
        InvalidInputError: When a value is out of range.
    """
    goals: dict[str, float] = {}
    if weekly_lectures is not None:
        if not 1 <= weekly_lectures <= 50:
            raise InvalidInputError("每週講數目標必須是 1 到 50")
        goals["weekly_lectures"] = weekly_lectures
    if gain is not None:
        if not 1 <= gain <= 100:
            raise InvalidInputError("進步目標必須是 1 到 100 分")
        goals["gain"] = gain
    repo.save_goals(goals)
    return insights_payload(repo)


def usage_payload(repo: LearningDataRepoProtocol) -> dict[str, Any]:
    """Feature usage and the features idle for 30+ days (R22, R29).

    Args:
        repo: Learning data repository.

    Returns:
        `{"features", "tracking_since", "unused", "idle_days"}`.
    """
    rows, since = repo.usage()
    unused = unused_features({r["name"]: r["last_used_at"] for r in rows}, since)
    features = [dict(r, last_used_at=r["last_used_at"].isoformat()) for r in rows]
    return {
        "features": features,
        "tracking_since": since.isoformat() if since else None,
        "unused": unused,
        "idle_days": IDLE_DAYS,
    }


def record_usage(repo: LearningDataRepoProtocol, counts: dict[str, Any]) -> dict[str, int]:
    """Store a usage report from the page (invalid names are ignored).

    Args:
        repo: Learning data repository.
        counts: Feature name -> count.

    Returns:
        `{"recorded": n}`.
    """
    clean = valid_names(counts)
    if clean:
        repo.record_usage(clean)
    return {"recorded": len(clean)}


def export_zip(repo: LearningDataRepoProtocol) -> bytes:
    """CSV zip of the learning tables (R24).

    Args:
        repo: Learning data repository.

    Returns:
        Zip bytes.
    """
    return build_export_zip(repo.export_tables())


def retention_payload(cfg: AppConfig) -> dict[str, Any]:
    """Entries of deleted/ past the retention period (R23).

    Args:
        cfg: Application configuration.

    Returns:
        `{"retention_days", "expired", "total_bytes", "disk"}`.
    """
    rows = list_expired(cfg.deleted_dir)
    return {
        "retention_days": RETENTION_DAYS,
        "expired": rows,
        "total_bytes": sum(int(r["bytes"]) for r in rows),
        "disk": disk_usage(cfg),
    }


DISK_FOLDERS = ("study", "scratch", "deleted", "state", "backups", "logs", "db")


def disk_usage(cfg: AppConfig) -> dict[str, int]:
    """Bytes used by each top-level folder of DATA_DIR (SPEC-032 R25).

    Args:
        cfg: Application configuration.

    Returns:
        Folder name -> bytes (missing folders are 0).
    """
    out: dict[str, int] = {}
    for name in DISK_FOLDERS:
        root = cfg.data_dir / name
        out[name] = sum(f.stat().st_size for f in root.rglob("*") if f.is_file()) if root.is_dir() else 0
    return out


def purge_payload(cfg: AppConfig, names: list[str], confirm: bool) -> dict[str, Any]:
    """Permanently delete chosen expired entries of deleted/ (only with confirm).

    Args:
        cfg: Application configuration.
        names: Entry names.
        confirm: Must be True.

    Returns:
        Purge result.
    """
    return purge_expired(cfg.deleted_dir, names, confirm)


def db_check_payload(cfg: AppConfig) -> dict[str, Any]:
    """Run the database health check and backup now (R13).

    Args:
        cfg: Application configuration.

    Returns:
        Check result.
    """
    return check_database(cfg)
