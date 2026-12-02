"""MCP tools for course and artifact-type options, selection and output profile (SPEC-006, SPEC-019,
SPEC-030 R8).
"""

from __future__ import annotations

import json
import logging
from typing import Any

from mcp.server.mcpserver import MCPServer

from notebooklm_batch_studio.entrypoints.mcp_confirm import confirm_warning
from notebooklm_batch_studio.services.folder_browser import browse_folders
from notebooklm_batch_studio.services.orchestrator import BatchStudioService

logger = logging.getLogger(__name__)


def _set_course_options_payload(
    active_service: BatchStudioService, code: str, options: dict[str, Any], confirm: bool
) -> str:
    """Validate confirmation and update course-level generation options.

    Args:
        active_service: Orchestrator service.
        code: Course code.
        options: Generation option updates.
        confirm: Explicit confirmation flag.

    Returns:
        JSON string response.
    """
    if not confirm:
        return json.dumps(
            {"confirmed": False, "warning": "Set confirm=True to save these options.", "options": options},
            ensure_ascii=False,
        )
    try:
        return json.dumps(active_service.course_settings.set_options(code, options), ensure_ascii=False)
    except Exception as exc:
        logger.warning("mcp_course_option_tools: handled error: %s", exc, exc_info=True)
        return json.dumps({"error": str(exc)}, ensure_ascii=False)


def _set_artifact_types_payload(
    active_service: BatchStudioService, code: str, selection: tuple[list[str], list[str]], confirm: bool
) -> str:
    """Validate confirmation and update enabled artifact types for a course.

    Args:
        active_service: Orchestrator service.
        code: Course code.
        selection: Tuple of `(chapter_types, course_types)`.
        confirm: Explicit confirmation flag.

    Returns:
        JSON string response.
    """
    chapter, course = selection
    if not confirm:
        return json.dumps(
            {"confirmed": False, "warning": "Set confirm=True to apply; added types spend quota."},
            ensure_ascii=False,
        )
    try:
        result = active_service.course_settings.set_artifact_selection(code, chapter, course)
    except Exception as exc:
        logger.warning("mcp_course_option_tools: handled error: %s", exc, exc_info=True)
        return json.dumps({"error": str(exc)}, ensure_ascii=False)
    if result.get("queued", 0) + result.get("revived", 0) > 0:
        active_service.start_queue()
    return json.dumps(result, ensure_ascii=False)


def register_course_option_tools(mcp: MCPServer, active_service: BatchStudioService) -> None:
    """Register get_course_options and set_course_options tools.

    Args:
        mcp: MCPServer instance.
        active_service: Orchestrator service.
    """

    @mcp.tool()
    def get_course_options(code: str) -> str:
        """Read a course's Gemini Notebook generation options and allowed values (read-only).

        Args:
            code: Course code.

        Returns:
            JSON string with current options and choices.
        """
        try:
            return json.dumps(active_service.course_settings.get_options(code), ensure_ascii=False, indent=2)
        except Exception as exc:
            logger.warning("mcp_course_option_tools: handled error: %s", exc, exc_info=True)
            return json.dumps({"error": str(exc)}, ensure_ascii=False)

    @mcp.tool()
    def set_course_options(code: str, options: dict[str, Any], confirm: bool = False) -> str:
        """Change a course's generation options (requires confirm=True).

        Args:
            code: Course code.
            options: Option name to new value, e.g. {"infographic_orientation": "portrait"}.
            confirm: Must be True to save the change.

        Returns:
            JSON string with the updated options, or a confirmation warning.
        """
        return _set_course_options_payload(active_service, code, options, confirm)


def register_selection_tools(mcp: MCPServer, active_service: BatchStudioService) -> None:
    """Register folder browsing and course artifact selection tools.

    Args:
        mcp: MCPServer instance.
        active_service: Orchestrator service.
    """
    _register_folder_and_type_read_tools(mcp, active_service)
    _register_type_write_tool(mcp, active_service)


def _register_folder_and_type_read_tools(mcp: MCPServer, active_service: BatchStudioService) -> None:
    """Register list_folders and get_course_artifact_types tools.

    Args:
        mcp: MCPServer instance.
        active_service: Orchestrator service.
    """

    @mcp.tool()
    def list_folders(path: str = "") -> str:
        """List sub-folders and their PDF counts, to find course folders (read-only).

        Args:
            path: Absolute folder inside the home directory; empty for the starting shortcuts.

        Returns:
            JSON string with the folder, its parent and sub-folders.
        """
        try:
            data = browse_folders(path or None, active_service.config)
            return json.dumps(data, ensure_ascii=False, indent=2)
        except ValueError as exc:
            return json.dumps({"error": str(exc)}, ensure_ascii=False)

    @mcp.tool()
    def get_course_artifact_types(code: str) -> str:
        """Read which artifact types a course generates (read-only).

        Args:
            code: Course code.

        Returns:
            JSON string with selected chapter / course types and the choices.
        """
        try:
            result = active_service.course_settings.get_artifact_selection(code)
            return json.dumps(result, ensure_ascii=False, indent=2)
        except Exception as exc:
            logger.warning("mcp_course_option_tools: handled error: %s", exc, exc_info=True)
            return json.dumps({"error": str(exc)}, ensure_ascii=False)


def _register_type_write_tool(mcp: MCPServer, active_service: BatchStudioService) -> None:
    """Register set_course_artifact_types tool.

    Args:
        mcp: MCPServer instance.
        active_service: Orchestrator service.
    """

    @mcp.tool()
    def set_course_artifact_types(
        code: str, chapter: list[str], course: list[str], confirm: bool = False
    ) -> str:
        """Change which artifact types a course generates (requires confirm=True).

        Args:
            code: Course code.
            chapter: Per-lecture artifact type values.
            course: Course-wide artifact type values.
            confirm: Must be True to apply.

        Returns:
            JSON string with queued / revived / skipped counts, or a confirmation warning.
        """
        return _set_artifact_types_payload(active_service, code, (chapter, course), confirm)


def _set_course_profile_payload(
    active_service: BatchStudioService, course_code: str, profile: str, confirm: bool
) -> str:
    """Update a course's active profile when confirmed.

    Args:
        active_service: Orchestrator service.
        course_code: Course code identifier.
        profile: Target profile name.
        confirm: Must be True to commit the update.

    Returns:
        Result JSON or confirmation warning.
    """
    if not confirm:
        return confirm_warning(
            f"Action not confirmed. Pass confirm=True to update course {course_code} profile to '{profile}'."
        )
    try:
        payload = active_service.set_course_profile(course_code, profile)
        return json.dumps(payload, ensure_ascii=False, indent=2)
    except Exception as exc:
        logger.warning("mcp_course_option_tools: handled error: %s", exc, exc_info=True)
        return json.dumps({"error": str(exc)}, ensure_ascii=False)


def register_course_profile_tool(mcp: MCPServer, active_service: BatchStudioService) -> None:
    """Register the set_course_profile MCP tool.

    Args:
        mcp: MCPServer instance.
        active_service: Orchestrator service.
    """

    @mcp.tool()
    def set_course_profile(course_code: str, profile: str, confirm: bool = False) -> str:
        """Update active profile for a course (requires confirm=True).

        Args:
            course_code: Course code identifier.
            profile: Target profile ('full', 'quiz-only', 'exam-prep').
            confirm: Must be set to True to commit the profile update.

        Returns:
            Result JSON or confirmation prompt.
        """
        return _set_course_profile_payload(active_service, course_code, profile, confirm)
