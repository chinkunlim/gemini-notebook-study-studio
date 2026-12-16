"""HTTP routes for focus rounds finished on the ESP32 Companion (SPEC-044 R2, R3)."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

from notebooklm_batch_studio.adapters.db.focus_repository import FocusRepository
from notebooklm_batch_studio.services import focus_log

logger = logging.getLogger(__name__)

focus_log_router = APIRouter()


class FocusSessionRequest(BaseModel):
    """One finished focus round, as the Companion bridge sends it."""

    key: str = Field(description="De-duplication key, 1–64 of A-Z a-z 0-9 - _; a retry reuses it")
    source: str = Field(default="esp32", description="Where the round ran (only esp32 for now)")
    minutes: int = Field(description="Length of the round, 1–180 minutes")
    course_code: str | None = Field(default=None, description="Active course code, if known")


class FocusRecorded(BaseModel):
    """Result of storing a round."""

    recorded: bool = Field(description="False when the key was already stored")


def _with_repo(request: Request, fn: Any, *args: Any) -> Any:
    """Run `fn(repo, *args)` inside a request session.

    Args:
        request: Incoming request (`app.state.session_factory`).
        fn: Service function taking the repository first.
        *args: Extra arguments.

    Returns:
        Whatever `fn` returns.
    """
    with request.app.state.session_factory() as db:
        return fn(FocusRepository(db), *args)


@focus_log_router.post(
    "/api/focus-sessions",
    tags=["Learning"],
    operation_id="record_focus_session",
    response_model=FocusRecorded,
)
def post_focus_session(body: FocusSessionRequest, request: Request) -> dict[str, bool]:
    """Store one focus round finished on the ESP32 Companion; a repeated key is not counted again.

    Args:
        body: The round.
        request: Incoming request.

    Returns:
        `{"recorded": bool}`.
    """
    return dict(_with_repo(request, focus_log.record_session, body.model_dump()))


@focus_log_router.get("/api/focus-sessions/summary", tags=["Learning"], operation_id="get_focus_summary")
def get_focus_summary(request: Request) -> dict[str, Any]:
    """Focus minutes and rounds today and over the last 7 days, plus minutes per day.

    Args:
        request: Incoming request.

    Returns:
        Summary dictionary.
    """
    return dict(_with_repo(request, focus_log.summary_payload))
