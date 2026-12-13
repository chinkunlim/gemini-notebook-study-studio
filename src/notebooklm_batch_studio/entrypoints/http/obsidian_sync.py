"""HTTP routes for manual selective Obsidian / iCloud note sync (SPEC-041)."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Query, Request
from pydantic import BaseModel, Field

from notebooklm_batch_studio.domain.exceptions import InvalidInputError
from notebooklm_batch_studio.entrypoints.http_conventions import http_error
from notebooklm_batch_studio.services.obsidian_sync import list_sync_candidates, sync_selected_notes
from notebooklm_batch_studio.services.orchestrator import BatchStudioService

logger = logging.getLogger(__name__)

obsidian_sync_router = APIRouter()


class ObsidianSyncRequest(BaseModel):
    """Body for syncing selected `.md` notes to Obsidian."""

    rel_paths: list[str] = Field(..., description="Selected note paths relative to study_root_dir")
    target_dir: str | None = Field(None, description="Optional target Obsidian folder override")


@obsidian_sync_router.get(
    "/api/obsidian/candidates",
    tags=["Notes"],
    operation_id="list_obsidian_sync_candidates",
)
def list_obsidian_candidates_endpoint(
    request: Request,
    course_code: str | None = Query(None, description="Optional course code filter"),
) -> dict[str, Any]:
    """List final `.md` notes eligible for manual Obsidian sync.

    Args:
        request: Incoming HTTP request context.
        course_code: Optional course filter.

    Returns:
        Dictionary containing `target_dir` and `items`.
    """
    svc: BatchStudioService = request.app.state.service
    items = list_sync_candidates(svc.config.study_root_dir, course_code=course_code)
    target = str(svc.config.obsidian_sync_dir) if svc.config.obsidian_sync_dir else ""
    return {"target_dir": target, "items": items}


@obsidian_sync_router.post(
    "/api/obsidian/sync",
    tags=["Notes"],
    operation_id="sync_notes_to_obsidian",
)
def sync_obsidian_notes_endpoint(payload: ObsidianSyncRequest, request: Request) -> dict[str, Any]:
    """Sync user-selected `.md` notes to the configured or specified Obsidian directory.

    Args:
        payload: Selected note paths and optional destination directory.
        request: Incoming HTTP request context.

    Returns:
        Sync summary or `permission_denied` details.
    """
    svc: BatchStudioService = request.app.state.service
    raw_target = (payload.target_dir or "").strip()
    target_dir = Path(raw_target).expanduser() if raw_target else svc.config.obsidian_sync_dir
    if target_dir is None:
        raise http_error(InvalidInputError("尚未設定 OBSIDIAN_SYNC_DIR 或目標資料夾"), 400)
    try:
        return sync_selected_notes(svc.config.study_root_dir, target_dir, payload.rel_paths)
    except InvalidInputError as exc:
        raise http_error(exc, 400) from exc
