"""HTTP routes for Note Studio multi-version prompts, AI drafting, custom steps, and PDF export (SPEC-043)."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from notebooklm_batch_studio.adapters.note_driver_factory import build_note_driver_factory
from notebooklm_batch_studio.adapters.ollama.client import OllamaClient
from notebooklm_batch_studio.adapters.pdf_html_renderer import PlaywrightHtmlToPdfRenderer
from notebooklm_batch_studio.domain.note_pipeline import NoteBackend
from notebooklm_batch_studio.domain.path_safety import PathSafetyError
from notebooklm_batch_studio.entrypoints.http.notes import _service
from notebooklm_batch_studio.services.notes.custom_prompt_ai import ai_draft_prompt
from notebooklm_batch_studio.services.notes.custom_prompts import (
    activate_prompt_version,
    create_custom_step,
    get_prompt_editor_state,
    reset_custom_prompt,
    save_custom_prompt,
)
from notebooklm_batch_studio.services.notes.module_prompts import ModulePromptError
from notebooklm_batch_studio.services.notes.note_paths import ChapterNoteRequest
from notebooklm_batch_studio.services.notes.note_pdf_export import export_note_markdown_to_pdf

logger = logging.getLogger(__name__)

notes_custom_router = APIRouter(prefix="/api/notes", tags=["notes"])


class CustomPromptSaveRequest(BaseModel):
    """Request body for saving a named user-customized prompt version.

    Attributes:
        template: Edited prompt body text.
        version_name: User-chosen version label.
    """

    template: str = Field(..., min_length=1)
    version_name: str = "我的自訂版"


class ActivatePromptVersionRequest(BaseModel):
    """Request body for switching the active prompt version for a step.

    Attributes:
        step_id: Pipeline step identifier.
        version_name: `default` or saved version name.
    """

    step_id: str = Field(..., min_length=1)
    version_name: str = Field(..., min_length=1)


class CreateCustomStepRequest(BaseModel):
    """Request body for creating a new custom prompt step (`09+`).

    Attributes:
        step_id: New step identifier (lowercase alphanumeric, `_`, `-`).
        title: Human-readable title.
        template: Optional initial template (defaults to standard compliant skeleton).
    """

    step_id: str = Field(..., min_length=2)
    title: str = Field(..., min_length=1)
    template: str = ""


class AiDraftPromptRequest(BaseModel):
    """Request body for AI-assisted prompt drafting or refinement.

    Attributes:
        step_id: Target step identifier.
        title: Step title.
        goal: Plain-language goal describing what the prompt should produce.
        base_template: Optional existing template to refine.
        mode: `ollama`, `gemini_web`, or `copy`.
        model: Gemini Web model name when `mode == "gemini_web"`.
    """

    step_id: str = Field(..., min_length=1)
    title: str = ""
    goal: str = ""
    base_template: str = ""
    mode: str = "ollama"
    model: str = "Hydrogen"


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
    """Return the active prompt template, versions, and custom override state.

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
    """Save a named user-customized prompt version under `DATA_DIR/prompts/`.

    Args:
        step_id: Pipeline step identifier.
        body: Edited template body and version name.
        request: Incoming FastAPI request.

    Returns:
        Updated prompt editor state dictionary.
    """
    svc = _service(request)
    try:
        return save_custom_prompt(
            step_id,
            body.template,
            override_dir=svc.override_prompt_dir,
            version_name=body.version_name,
        )
    except (ModulePromptError, PathSafetyError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@notes_custom_router.post("/prompts/activate")
def post_activate_prompt_version(body: ActivatePromptVersionRequest, request: Request) -> dict[str, Any]:
    """Switch the active prompt version for a step (`default` or saved version name).

    Args:
        body: Step and version selection payload.
        request: Incoming FastAPI request.

    Returns:
        Updated prompt editor state dictionary.
    """
    svc = _service(request)
    try:
        return activate_prompt_version(body.step_id, body.version_name, override_dir=svc.override_prompt_dir)
    except (ModulePromptError, PathSafetyError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@notes_custom_router.delete("/prompts/custom/{step_id}")
def delete_custom_prompt(step_id: str, request: Request, version_name: str = "") -> dict[str, Any]:
    """Delete a saved named version or revert the step back to the bundled default.

    Args:
        step_id: Pipeline step identifier.
        request: Incoming FastAPI request.
        version_name: Optional named version to delete; empty reverts to default.

    Returns:
        Updated prompt editor state dictionary.
    """
    svc = _service(request)
    try:
        return reset_custom_prompt(step_id, override_dir=svc.override_prompt_dir, version_name=version_name)
    except (ModulePromptError, PathSafetyError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@notes_custom_router.post("/prompts/steps")
def post_create_custom_step(body: CreateCustomStepRequest, request: Request) -> dict[str, Any]:
    """Create a brand-new user prompt step (`09+`) initialized with the standard skeleton.

    Args:
        body: New step ID, title, and optional initial template.
        request: Incoming FastAPI request.

    Returns:
        Prompt editor state dictionary for the created step.
    """
    svc = _service(request)
    try:
        return create_custom_step(
            body.step_id, body.title, body.template, override_dir=svc.override_prompt_dir
        )
    except (ModulePromptError, PathSafetyError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@notes_custom_router.post("/prompts/ai-draft")
def post_ai_draft_prompt(body: AiDraftPromptRequest, request: Request) -> dict[str, Any]:
    """Draft or refine a compliant prompt via Ollama, Gemini Web, or copyable meta-prompt.

    Args:
        body: Goal, step metadata, mode, and optional existing template.
        request: Incoming FastAPI request.

    Returns:
        Dictionary with `used_ai`, `mode`, `template`, `meta_prompt`, and `warning`.
    """
    cfg = request.app.state.config
    ollama = OllamaClient(cfg.ollama_url, cfg.ollama_model) if cfg.ollama_enabled else None
    gemini_factory = None
    if body.mode == "gemini_web":
        req_stub = ChapterNoteRequest(
            course_key="ai_draft",
            course_name="ai_draft",
            chapter_id="ch00",
            backend=NoteBackend.GEMINI_WEB,
            model=body.model,
        )
        factory = build_note_driver_factory(cfg)
        gemini_factory = lambda: factory(req_stub)  # noqa: E731
    return ai_draft_prompt(
        body.goal,
        body.step_id,
        body.title or body.step_id,
        ollama_client=ollama,
        base_template=body.base_template,
        mode=body.mode,
        gemini_driver_factory=gemini_factory,
        model=body.model,
    )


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
