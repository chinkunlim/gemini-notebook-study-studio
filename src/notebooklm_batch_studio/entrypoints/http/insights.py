"""HTTP routes for learning insights, local feature usage, learning data export, deleted/ retention
and the database check (SPEC-031 R13, R21–R24, R29)."""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel, Field

from notebooklm_batch_studio.adapters.db.learning_data_repository import LearningDataRepository
from notebooklm_batch_studio.entrypoints.http_conventions import http_error
from notebooklm_batch_studio.services import learning_data_actions as actions

logger = logging.getLogger(__name__)

insights_router = APIRouter()


class UsageReport(BaseModel):
    """Usage counts the page sends in batches."""

    counts: dict[str, int] = Field(default_factory=dict, description="feature name -> times used")


class GoalsRequest(BaseModel):
    """Learning goals (SPEC-032 R26); omitted values stay as they are."""

    weekly_lectures: float | None = Field(default=None, description="lectures per week, 1–50")
    gain: float | None = Field(default=None, description="second-attempt improvement in points, 1–100")


class PurgeRequest(BaseModel):
    """Entries of deleted/ the user chose to delete permanently."""

    names: list[str] = Field(default_factory=list)
    confirm: bool = Field(default=False, description="Must be true; deletion cannot be undone")


def _repo_call(request: Request, fn: Any, *args: Any) -> Any:
    """Run `fn(repo, *args)` inside a request session.

    Args:
        request: Incoming request (`app.state.session_factory`).
        fn: Payload builder taking the repository first.
        *args: Extra arguments.

    Returns:
        Whatever `fn` returns.
    """
    with request.app.state.session_factory() as db:
        return fn(LearningDataRepository(db), *args)


@insights_router.get("/api/insights", tags=["Learning"], operation_id="get_insights")
def get_insights(request: Request) -> dict[str, Any]:
    """Lectures studied per week, second-attempt quiz gain and study streak.

    Args:
        request: Incoming request.

    Returns:
        Insights dictionary.
    """
    return dict(_repo_call(request, actions.insights_payload))


@insights_router.put("/api/insights/goals", tags=["Learning"], operation_id="set_learning_goals")
def set_learning_goals(body: GoalsRequest, request: Request) -> dict[str, Any]:
    """Save learning goals and return the insights with progress.

    Args:
        body: Goals to change.
        request: Incoming request.

    Returns:
        Insights dictionary.
    """
    try:
        return dict(_repo_call(request, actions.goals_payload, body.weekly_lectures, body.gain))
    except ValueError as exc:
        raise http_error(exc, 422) from exc


@insights_router.get("/api/usage", tags=["Learning"], operation_id="get_feature_usage")
def get_usage(request: Request) -> dict[str, Any]:
    """Local feature usage and the features unused for 30 days.

    Args:
        request: Incoming request.

    Returns:
        Usage dictionary.
    """
    return dict(_repo_call(request, actions.usage_payload))


@insights_router.post("/api/usage", tags=["Learning"], operation_id="record_feature_usage")
def post_usage(body: UsageReport, request: Request) -> dict[str, int]:
    """Store usage counts reported by the page (names and counts only).

    Args:
        body: Counts.
        request: Incoming request.

    Returns:
        `{"recorded": n}`.
    """
    return dict(_repo_call(request, actions.record_usage, body.counts))


@insights_router.get("/api/study/export.zip", tags=["Learning"], operation_id="export_learning_data")
def export_learning_data(request: Request) -> Response:
    """Download quizzes, mistakes, reviews and finished steps as CSV files in a zip.

    Args:
        request: Incoming request.

    Returns:
        Zip attachment.
    """
    data = _repo_call(request, actions.export_zip)
    name = f"learning-data-{datetime.now():%Y%m%d}.zip"
    return Response(
        data, media_type="application/zip", headers={"Content-Disposition": f'attachment; filename="{name}"'}
    )


@insights_router.get("/api/data/deleted", tags=["Maintenance"], operation_id="list_expired_deleted")
def list_expired_deleted(request: Request) -> dict[str, Any]:
    """Entries of DATA_DIR/deleted/ older than 90 days.

    Args:
        request: Incoming request.

    Returns:
        Retention listing.
    """
    return actions.retention_payload(request.app.state.config)


@insights_router.post("/api/data/deleted/purge", tags=["Maintenance"], operation_id="purge_expired_deleted")
def purge_expired_deleted(body: PurgeRequest, request: Request) -> dict[str, Any]:
    """Permanently delete chosen expired entries of deleted/ (requires confirm).

    Args:
        body: Names and confirm flag.
        request: Incoming request.

    Returns:
        Purge result.
    """
    return actions.purge_payload(request.app.state.config, body.names, body.confirm)


@insights_router.post("/api/system/db-check", tags=["Maintenance"], operation_id="check_database")
def check_database_now(request: Request) -> dict[str, Any]:
    """Run the database integrity check and make a backup now.

    Args:
        request: Incoming request.

    Returns:
        Check result.
    """
    return actions.db_check_payload(request.app.state.config)
