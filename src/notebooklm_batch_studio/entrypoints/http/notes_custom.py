"""HTTP routes for Note Studio custom prompt overrides and deterministic PDF export (SPEC-043)."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from notebooklm_batch_studio.adapters.pdf_html_renderer import PlaywrightHtmlToPdfRenderer
from notebooklm_batch_studio.domain.path_safety import PathSafetyError
from notebooklm_batch_studio.entrypoints.http.notes import _service
from notebooklm_batch_studio.services.notes.custom_prompts import (
    get_prompt_editor_state,
    reset_custom_prompt,
    save_custom_prompt,
)
from notebooklm_batch_studio.services.notes.module_prompts import ModulePromptError
from notebooklm_batch_studio.services.notes.note_pdf_export import export_note_markdown_to_pdf

logger = logging.getLogger(__name__)

notes_custom_router = APIRouter(prefix="/api/notes", tags=["notes"])


class CustomPromptSaveRequest(BaseModel):
    """Request body for saving a user-customized prompt template.

    Attributes:
        template: Edited prompt body text.
    """

    template: str = Field(..., min_length=1)


class ExportNotePdfRequest(BaseModel):
    """Request body for exporting a stitched chapter `.md` note to `.pdf`.

    Attributes:
        course_key: Course identifier.
        chapter_id: Chapter identifier (e.g. `ch01`).
    """

    course_key: str = Field(..., min_length=1)
    chapter_id: str = Field(..., min_length=1)


@notes_custom_router.get("/prompts/editor/{step_id}")
def get_custom_prompt_editor(step_id: str, request: Request) -> dict[str, Any]:
    """Return the active prompt template and whether a custom override exists.

    Args:
        step_id: Pipeline step identifier.
        request: Incoming FastAPI request.

    Returns:
        Prompt editor state dictionary.
    """
    svc = _service(request)
    try:
        return get_prompt_editor_state(step_id, override_dir=svc.override_prompt_dir)
    except ModulePromptError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@notes_custom_router.put("/prompts/custom/{step_id}")
def put_custom_prompt(step_id: str, body: CustomPromptSaveRequest, request: Request) -> dict[str, Any]:
    """Save a user-customized prompt template under `DATA_DIR/prompts/`.

    Args:
        step_id: Pipeline step identifier.
        body: Edited template body.
        request: Incoming FastAPI request.

    Returns:
        Updated prompt editor state dictionary.
    """
    svc = _service(request)
    try:
        return save_custom_prompt(step_id, body.template, override_dir=svc.override_prompt_dir)
    except ModulePromptError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@notes_custom_router.delete("/prompts/custom/{step_id}")
def delete_custom_prompt(step_id: str, request: Request) -> dict[str, Any]:
    """Remove a user's custom prompt override and revert to the bundled default.

    Args:
        step_id: Pipeline step identifier.
        request: Incoming FastAPI request.

    Returns:
        Updated prompt editor state dictionary.
    """
    svc = _service(request)
    try:
        return reset_custom_prompt(step_id, override_dir=svc.override_prompt_dir)
    except ModulePromptError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@notes_custom_router.post("/export-pdf")
def export_note_pdf(body: ExportNotePdfRequest, request: Request) -> dict[str, Any]:
    """Export a stitched chapter `.md` note to a deterministic `.pdf` file next to it.

    Args:
        body: Course and chapter identifiers.
        request: Incoming FastAPI request.

    Returns:
        Dictionary with `ok`, `md_path`, and `pdf_path`.
    """
    svc = _service(request)
    try:
        note = svc.read_stitched_note(body.course_key, body.chapter_id)
    except (FileNotFoundError, PathSafetyError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    md_path = Path(note["path"])
    try:
        pdf_path = export_note_markdown_to_pdf(md_path, PlaywrightHtmlToPdfRenderer())
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"ok": True, "md_path": str(md_path), "pdf_path": str(pdf_path)}
