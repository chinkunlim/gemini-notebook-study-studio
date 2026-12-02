"""HTTP routes for course identity: archive, restore, rename code, display name and adopting existing
outputs (SPEC-014, SPEC-016, SPEC-030 R8).
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from notebooklm_batch_studio.adapters.db.course_identity_repo import CourseIdentityRepository
from notebooklm_batch_studio.adapters.db.repository import CourseRepository, QueueRepository
from notebooklm_batch_studio.domain.exceptions import CourseNotFoundError
from notebooklm_batch_studio.domain.path_safety import PathSafetyError
from notebooklm_batch_studio.entrypoints.http.study_library import map_error, open_db_session
from notebooklm_batch_studio.entrypoints.http_conventions import http_error
from notebooklm_batch_studio.services.adopt_outputs import AdoptOutputsService
from notebooklm_batch_studio.services.course_display_name import set_course_display_name
from notebooklm_batch_studio.services.course_lifecycle import CourseLifecycleService

logger = logging.getLogger(__name__)

course_identity_router = APIRouter()


class RenameCourseRequest(BaseModel):
    """Body for previewing or applying a course-code rename."""

    new_code: str = Field(..., description="Replacement course code")
    dry_run: bool = Field(True, description="Preview impact without changing DB or files when True")


class CourseNameRequest(BaseModel):
    """Body for changing a course's display name (Refs: SPEC-016)."""

    name: str = Field(..., description="New display name; code, subject and folder stay unchanged")


class AdoptOutputsRequest(BaseModel):
    """Body for previewing or applying local NotebookLM output adoption."""

    dry_run: bool = Field(True, description="Preview matches without creating artifact_jobs when True")


@course_identity_router.post("/api/courses/{code}/archive", tags=["Courses"], operation_id="archive_course")
def archive_course(code: str, request: Request) -> dict[str, Any]:
    """Archive an active course so it drops from queue execution, Today, and due reviews.

    Args:
        code: Course identifier.
        request: Incoming HTTP request.

    Returns:
        Status summary dictionary.
    """
    cfg = request.app.state.config
    try:
        with open_db_session(request) as db:
            svc = CourseLifecycleService(
                CourseRepository(db), QueueRepository(db), CourseIdentityRepository(db), cfg
            )
            return svc.archive(code)
    except ValueError as exc:
        raise map_error(exc) from exc


@course_identity_router.post("/api/courses/{code}/restore", tags=["Courses"], operation_id="restore_course")
def restore_course(code: str, request: Request) -> dict[str, Any]:
    """Restore an archived course back to active status.

    Args:
        code: Course identifier.
        request: Incoming HTTP request.

    Returns:
        Status summary dictionary.
    """
    cfg = request.app.state.config
    try:
        with open_db_session(request) as db:
            svc = CourseLifecycleService(
                CourseRepository(db), QueueRepository(db), CourseIdentityRepository(db), cfg
            )
            return svc.restore(code)
    except ValueError as exc:
        raise map_error(exc) from exc


@course_identity_router.post(
    "/api/courses/{code}/rename", tags=["Courses"], operation_id="rename_course_code"
)
def rename_course_code(code: str, body: RenameCourseRequest, request: Request) -> dict[str, Any]:
    """Preview (default `dry_run=True`) or apply a transactional course-code rename.

    Args:
        code: Existing course identifier.
        body: Replacement code and `dry_run` flag.
        request: Incoming HTTP request.

    Returns:
        Affected row and file counts dictionary.
    """
    cfg = request.app.state.config
    try:
        with open_db_session(request) as db:
            svc = CourseLifecycleService(
                CourseRepository(db), QueueRepository(db), CourseIdentityRepository(db), cfg
            )
            return svc.rename(code, body.new_code, dry_run=body.dry_run)
    except (PathSafetyError, ValueError) as exc:
        raise map_error(exc) from exc


@course_identity_router.post(
    "/api/courses/{code}/adopt-outputs", tags=["Courses"], operation_id="adopt_existing_outputs"
)
def adopt_course_outputs(
    code: str, request: Request, body: AdoptOutputsRequest | None = None
) -> dict[str, Any]:
    """Adopt pre-existing local NotebookLM outputs into `done` jobs (defaults to `dry_run=True`).

    Args:
        code: Registered course identifier.
        request: Incoming HTTP request.
        body: Optional request payload toggling `dry_run`.

    Returns:
        Summary payload with per-lecture matches, `unmapped_files`, and counters.
    """
    cfg = request.app.state.config
    dry_run = True if body is None else body.dry_run
    try:
        with open_db_session(request) as db:
            return AdoptOutputsService(cfg, CourseRepository(db), QueueRepository(db)).adopt_existing_outputs(
                code, dry_run=dry_run
            )
    except (CourseNotFoundError, PathSafetyError, ValueError) as exc:
        raise map_error(exc) from exc


@course_identity_router.put(
    "/api/courses/{code}/name", tags=["Courses"], operation_id="set_course_display_name"
)
def set_course_name(code: str, body: CourseNameRequest, request: Request) -> dict[str, str]:
    """Change only a course's display name (Refs: SPEC-016).

    Args:
        code: Course identifier.
        body: New display name payload.
        request: Incoming HTTP request.

    Returns:
        `{"code", "name"}` of the updated course.
    """
    try:
        with open_db_session(request) as db:
            return set_course_display_name(CourseRepository(db), code, body.name)
    except CourseNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise http_error(exc, 422) from exc
