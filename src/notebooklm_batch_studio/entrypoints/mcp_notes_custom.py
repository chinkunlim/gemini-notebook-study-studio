"""MCP tools for Note Studio custom prompt overrides and deterministic PDF export (SPEC-043)."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Callable

from mcp.server.mcpserver import MCPServer

from notebooklm_batch_studio.adapters.pdf_html_renderer import PlaywrightHtmlToPdfRenderer
from notebooklm_batch_studio.services.notes.custom_prompts import (
    get_prompt_editor_state,
    reset_custom_prompt,
    save_custom_prompt,
)
from notebooklm_batch_studio.services.notes.note_pdf_export import export_note_markdown_to_pdf
from notebooklm_batch_studio.services.notes.note_pipeline_service import NotePipelineService

logger = logging.getLogger(__name__)


def _wrap_json(fn: Callable[[], Any]) -> str:
    """Run a helper call and serialize result or error as JSON.

    Args:
        fn: Zero-argument callable.

    Returns:
        Formatted JSON string.
    """
    try:
        return json.dumps(fn(), ensure_ascii=False, indent=2)
    except Exception as exc:
        return json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2)


def _register_prompt_override_tools(
    mcp: MCPServer,
    get_service: Callable[[], NotePipelineService],
) -> None:
    """Register `notes_save_custom_prompt` and `notes_reset_custom_prompt`.

    Args:
        mcp: Target MCP server instance.
        get_service: Callable returning the active `NotePipelineService`.
    """

    @mcp.tool()
    def notes_save_custom_prompt(step_id: str, template: str, confirm: bool = False) -> str:
        """Save a user-customized prompt template under DATA_DIR (requires confirm=True).

        Args:
            step_id: Pipeline step identifier (e.g. `01_mindmap`).
            template: Edited prompt template body.
            confirm: Must be True to persist the custom prompt.

        Returns:
            JSON string with prompt editor state.
        """
        override_dir = get_service().override_prompt_dir
        if not confirm:
            return _wrap_json(lambda: {"confirmed": False, **get_prompt_editor_state(step_id, override_dir)})
        return _wrap_json(lambda: {"confirmed": True, **save_custom_prompt(step_id, template, override_dir)})

    @mcp.tool()
    def notes_reset_custom_prompt(step_id: str, confirm: bool = False) -> str:
        """Delete a user custom prompt override so the step reverts to default (requires confirm=True).

        Args:
            step_id: Pipeline step identifier.
            confirm: Must be True to delete the custom override.

        Returns:
            JSON string with updated prompt editor state.
        """
        override_dir = get_service().override_prompt_dir
        if not confirm:
            return _wrap_json(lambda: {"confirmed": False, **get_prompt_editor_state(step_id, override_dir)})
        return _wrap_json(lambda: {"confirmed": True, **reset_custom_prompt(step_id, override_dir)})


def _register_pdf_export_tool(
    mcp: MCPServer,
    get_service: Callable[[], NotePipelineService],
) -> None:
    """Register `notes_export_pdf`.

    Args:
        mcp: Target MCP server instance.
        get_service: Callable returning the active `NotePipelineService`.
    """

    @mcp.tool()
    def notes_export_pdf(course_key: str, chapter_id: str, confirm: bool = False) -> str:
        """Export a stitched chapter `.md` note to a deterministic `.pdf` file (requires confirm=True).

        Args:
            course_key: Course identifier.
            chapter_id: Chapter identifier (e.g. `ch01`).
            confirm: Must be True to render and write the PDF file.

        Returns:
            JSON string with `md_path` and `pdf_path`.
        """
        if not confirm:
            return json.dumps(
                {"confirmed": False, "course_key": course_key, "chapter_id": chapter_id},
                ensure_ascii=False,
            )

        def _export() -> dict[str, Any]:
            """Render the stitched Markdown file to PDF and return output paths."""
            note = get_service().read_stitched_note(course_key, chapter_id)
            md_path = Path(note["path"])
            pdf_path = export_note_markdown_to_pdf(md_path, PlaywrightHtmlToPdfRenderer())
            return {"confirmed": True, "ok": True, "md_path": str(md_path), "pdf_path": str(pdf_path)}

        return _wrap_json(_export)


def register_custom_note_tools(
    mcp: MCPServer,
    get_service: Callable[[], NotePipelineService],
) -> None:
    """Register `notes_save_custom_prompt`, `notes_reset_custom_prompt`, and `notes_export_pdf`.

    Args:
        mcp: Target MCP server instance.
        get_service: Callable returning the active `NotePipelineService`.
    """
    _register_prompt_override_tools(mcp, get_service)
    _register_pdf_export_tool(mcp, get_service)
