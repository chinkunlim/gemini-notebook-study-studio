"""HTTP routes for artifacts stored in Gemini Notebook: list, delete, export, retry, revise slides and
generate new ones (SPEC-030 R8).
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel, Field

from notebooklm_batch_studio.entrypoints.http_conventions import http_error
from notebooklm_batch_studio.entrypoints.schemas import (
    CinematicVideoRequest,
    ExportArtifactRequest,
    GenerateScopedArtifactRequest,
    ReviseSlideRequest,
)
from notebooklm_batch_studio.services.orchestrator import BatchStudioService
from notebooklm_batch_studio.services.remote_admin_service import RemoteAdminService

logger = logging.getLogger(__name__)

remote_artifacts_router = APIRouter()


@remote_artifacts_router.get(
    "/api/courses/{code}/remote-artifacts",
    tags=["Artifacts"],
    operation_id="list_remote_artifacts",
)
async def list_remote_artifacts_endpoint(code: str, request: Request) -> dict[str, Any]:
    """List remote Gemini Notebook artifacts annotated with active local version info.

    Args:
        code: Course identifier.
        request: Incoming HTTP request context.

    Returns:
        Dictionary with course code, notebook_id, and annotated remote artifacts.

    Raises:
        HTTPException: 404 if course not found, 502 if remote query fails.
    """
    service: BatchStudioService = request.app.state.service
    try:
        return await service.remote_ops.list_remote_artifacts(code)
    except ValueError as exc:
        raise http_error(exc, 404) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"讀取 Gemini Notebook 產出清單失敗：{exc}") from exc


@remote_artifacts_router.delete(
    "/api/courses/{code}/remote-artifacts/{artifact_id}",
    tags=["Artifacts"],
    operation_id="delete_remote_artifact",
)
async def delete_remote_artifact_endpoint(
    code: str,
    artifact_id: str,
    request: Request,
    delete_local: bool = Query(default=False),
) -> dict[str, Any]:
    """Delete a remote Gemini Notebook artifact and optionally remove local output.

    Args:
        code: Course identifier.
        artifact_id: Remote Gemini Notebook artifact identifier.
        request: Incoming HTTP request context.
        delete_local: Whether to also delete downloaded local files and mark job skipped.

    Returns:
        Deletion summary dictionary.

    Raises:
        HTTPException: 404 if course not found, 502 on remote deletion failure.
    """
    service: BatchStudioService = request.app.state.service
    try:
        return await service.remote_ops.delete_remote_artifact(code, artifact_id, delete_local=delete_local)
    except ValueError as exc:
        raise http_error(exc, 404) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"刪除 Gemini Notebook 產出失敗：{exc}") from exc


def _remote_admin(request: Request) -> RemoteAdminService:
    """Build a RemoteAdminService from app.state.service.

    Args:
        request: Incoming HTTP request context.

    Returns:
        Configured RemoteAdminService instance.
    """
    svc: BatchStudioService = request.app.state.service
    return RemoteAdminService(svc.course_repo, svc.notebooklm_client)


@remote_artifacts_router.get(
    "/api/courses/{code}/remote-artifacts/suggest-reports",
    tags=["Artifacts"],
    operation_id="suggest_course_reports",
)
async def suggest_course_reports_endpoint(code: str, request: Request) -> dict[str, Any]:
    """Ask Gemini Notebook for AI-suggested report topics for a course.

    Args:
        code: Course identifier.
        request: Incoming HTTP request context.

    Returns:
        Dictionary with course_code and suggested reports.
    """
    try:
        return await _remote_admin(request).suggest_reports(code)
    except ValueError as exc:
        raise http_error(exc, 404) from exc


@remote_artifacts_router.post(
    "/api/courses/{code}/remote-artifacts/cinematic-video",
    tags=["Artifacts"],
    operation_id="generate_cinematic_video",
)
async def generate_cinematic_video_endpoint(
    code: str, payload: CinematicVideoRequest, request: Request
) -> dict[str, Any]:
    """Generate a cinematic video overview in Gemini Notebook.

    Args:
        code: Course identifier.
        payload: Video focus instructions and optional lecture scope.
        request: Incoming HTTP request context.

    Returns:
        Summary dictionary with generated artifact_id.
    """
    try:
        return await _remote_admin(request).generate_cinematic_video(
            code, instructions=payload.instructions, lecture_no=payload.lecture_no
        )
    except ValueError as exc:
        raise http_error(exc, 404) from exc


@remote_artifacts_router.post(
    "/api/courses/{code}/remote-artifacts/{artifact_id}/revise-slide",
    tags=["Artifacts"],
    operation_id="revise_remote_slide",
)
async def revise_remote_slide_endpoint(
    code: str, artifact_id: str, payload: ReviseSlideRequest, request: Request
) -> dict[str, Any]:
    """Revise a single slide in an existing slide deck artifact.

    Args:
        code: Course identifier.
        artifact_id: Slide deck artifact identifier.
        payload: Zero-based slide index and revision prompt.
        request: Incoming HTTP request context.

    Returns:
        Summary dictionary with updated artifact_id.
    """
    try:
        return await _remote_admin(request).revise_slide(
            code, artifact_id, payload.slide_index, payload.prompt
        )
    except ValueError as exc:
        raise http_error(exc, 404) from exc


@remote_artifacts_router.post(
    "/api/courses/{code}/remote-artifacts/{artifact_id}/export",
    tags=["Artifacts"],
    operation_id="export_remote_artifact",
)
async def export_remote_artifact_endpoint(
    code: str, artifact_id: str, payload: ExportArtifactRequest, request: Request
) -> dict[str, Any]:
    """Export a remote report or data table to Google Docs or Sheets.

    Args:
        code: Course identifier.
        artifact_id: Remote artifact identifier.
        payload: Export title and artifact kind.
        request: Incoming HTTP request context.

    Returns:
        Export result dictionary.
    """
    try:
        return await _remote_admin(request).export_artifact(
            code, artifact_id, title=payload.title, kind=payload.kind
        )
    except ValueError as exc:
        raise http_error(exc, 404) from exc


@remote_artifacts_router.post(
    "/api/courses/{code}/remote-artifacts/{artifact_id}/retry",
    tags=["Artifacts"],
    operation_id="retry_remote_artifact",
)
async def retry_remote_artifact_endpoint(code: str, artifact_id: str, request: Request) -> dict[str, Any]:
    """Retry a failed remote artifact directly on Gemini Notebook.

    Args:
        code: Course identifier.
        artifact_id: Failed artifact identifier.
        request: Incoming HTTP request context.

    Returns:
        Retry status dictionary.
    """
    try:
        return await _remote_admin(request).retry_remote_artifact(code, artifact_id)
    except ValueError as exc:
        raise http_error(exc, 404) from exc


class LinkNotebookRequest(BaseModel):
    """Body for linking an existing remote Gemini Notebook to a course."""

    notebook_id: str = Field(..., min_length=1, description="Target Gemini Notebook ID")
    sync_artifacts: bool = Field(False, description="Whether to also sync existing remote artifacts")


@remote_artifacts_router.post(
    "/api/courses/{code}/remote-artifacts/generate",
    tags=["Artifacts"],
    operation_id="generate_scoped_remote_artifact",
)
async def generate_scoped_remote_artifact_endpoint(
    code: str, payload: GenerateScopedArtifactRequest, request: Request
) -> dict[str, Any]:
    """Generate a Studio artifact or custom report scoped to selected sources.

    Args:
        code: Course identifier.
        payload: Artifact kind, optional source_ids, and instructions.
        request: Incoming HTTP request context.

    Returns:
        Dictionary with created `artifact_id` and `source_count`.
    """
    try:
        return await _remote_admin(request).generate_from_sources(
            code, payload.kind, {"source_ids": payload.source_ids, "instructions": payload.instructions}
        )
    except ValueError as exc:
        raise http_error(exc, 400) from exc


@remote_artifacts_router.get(
    "/api/courses/{code}/remote-notebooks",
    tags=["Courses"],
    operation_id="find_similar_notebooks",
)
async def find_similar_notebooks_endpoint(code: str, request: Request) -> dict[str, Any]:
    """List remote Gemini Notebooks ranked by similarity to a course.

    Args:
        code: Course identifier.
        request: Incoming HTTP request context.

    Returns:
        Dictionary with `course_code`, `current_notebook_id`, and ranked `notebooks`.
    """
    service: BatchStudioService = request.app.state.service
    try:
        return await service.remote_ops.find_similar_notebooks(code)
    except Exception as exc:
        raise http_error(exc, 404) from exc


@remote_artifacts_router.post(
    "/api/courses/{code}/link-notebook",
    tags=["Courses"],
    operation_id="link_course_notebook",
)
async def link_course_notebook_endpoint(
    code: str, payload: LinkNotebookRequest, request: Request
) -> dict[str, Any]:
    """Link an existing remote Gemini Notebook to a course and optionally sync artifacts.

    Args:
        code: Course identifier.
        payload: Target notebook ID and optional sync flag.
        request: Incoming HTTP request context.

    Returns:
        Dictionary with `course_code`, `notebook_id`, and optional `sync` summary.
    """
    service: BatchStudioService = request.app.state.service
    try:
        return await service.remote_ops.link_course_notebook(
            code, payload.notebook_id, sync_artifacts=payload.sync_artifacts
        )
    except Exception as exc:
        raise http_error(exc, 404) from exc
