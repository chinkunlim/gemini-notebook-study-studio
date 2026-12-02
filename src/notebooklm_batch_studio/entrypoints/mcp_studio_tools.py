"""Study history, weaknesses, guide, and course settings MCP tools extracted from mcp_server."""

from __future__ import annotations

import json
import logging

from mcp.server.mcpserver import MCPServer

from notebooklm_batch_studio.domain.naming import naming_guide
from notebooklm_batch_studio.domain.usage_guide import usage_guide
from notebooklm_batch_studio.entrypoints.mcp_confirm import confirm_warning
from notebooklm_batch_studio.entrypoints.mcp_course_option_tools import (
    register_course_option_tools,
    register_course_profile_tool,
    register_selection_tools,
)
from notebooklm_batch_studio.services.orchestrator import BatchStudioService
from notebooklm_batch_studio.services.study_service import StudyTrackerService

logger = logging.getLogger(__name__)


def _get_weaknesses_payload(
    active_study: StudyTrackerService, course_code: str, lecture_no: int | None, only_unresolved: bool
) -> str:
    """Serialize weakness mistake records as formatted JSON.

    Args:
        active_study: Study tracker service.
        course_code: Course identifier.
        lecture_no: Optional lecture number filter.
        only_unresolved: When True, return only unresolved mistakes.

    Returns:
        Formatted JSON string of weakness records.
    """
    mistakes = active_study.get_weaknesses(
        course_code, lecture_no=lecture_no, only_unresolved=only_unresolved
    )
    res = [
        {
            "id": m.id,
            "course_code": m.course_code,
            "lecture_no": m.lecture_no,
            "question_text": m.question_text,
            "choices": m.choices,
            "correct_index": m.correct_index,
            "selected_index": m.selected_index,
            "explanation": m.explanation,
            "is_resolved": m.is_resolved,
            "created_at": m.created_at.isoformat() if m.created_at else None,
        }
        for m in mistakes
    ]
    return json.dumps(res, ensure_ascii=False, indent=2)


def _regenerate_artifact_payload(
    active_service: BatchStudioService, code: str, artifact_type: str, target_opts: tuple[int | None, bool]
) -> str:
    """Validate confirmation and enqueue a regenerated artifact version.

    Args:
        active_service: Orchestrator service.
        code: Course code.
        artifact_type: Artifact type value string.
        target_opts: Tuple of `(lecture_no, confirm)`.

    Returns:
        JSON string response.
    """
    lecture_no, confirm = target_opts
    if not confirm:
        warning = "Set confirm=True to enqueue; this spends Gemini Notebook quota."
        return json.dumps({"confirmed": False, "warning": warning}, ensure_ascii=False)
    try:
        res = active_service.course_settings.regenerate(code, lecture_no, artifact_type)
    except Exception as exc:
        logger.warning("mcp_studio_tools: handled error: %s", exc, exc_info=True)
        return json.dumps({"error": str(exc)}, ensure_ascii=False)
    active_service.start_queue()
    return json.dumps(res, ensure_ascii=False)


def _register_study_tools(mcp: MCPServer, active_study: StudyTrackerService) -> None:
    """Register student quiz history and weakness notebook tools.

    Args:
        mcp: MCPServer instance.
        active_study: Study tracker service.
    """
    _register_study_history_tool(mcp, active_study)
    _register_resolve_weakness_tool(mcp, active_study)
    _register_weakness_read_tool(mcp, active_study)


def _register_study_history_tool(mcp: MCPServer, active_study: StudyTrackerService) -> None:
    """Register the get_study_history MCP tool.

    Args:
        mcp: MCPServer instance.
        active_study: Study tracker service.
    """

    @mcp.tool()
    def get_study_history(course_code: str, lecture_no: int | None = None) -> str:
        """Retrieve student quiz attempt history for a course or specific lecture.

        Args:
            course_code: Course identifier (e.g. 'BIO101').
            lecture_no: Optional sequence number to filter attempts by lecture.

        Returns:
            JSON string containing list of quiz attempts and scores.
        """
        attempts = active_study.get_study_history(course_code, lecture_no=lecture_no)
        res = [
            {
                "id": a.id,
                "course_code": a.course_code,
                "lecture_no": a.lecture_no,
                "quiz_variant": a.quiz_variant,
                "score": a.score,
                "total_questions": a.total_questions,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
            for a in attempts
        ]
        return json.dumps(res, ensure_ascii=False, indent=2)


def _resolve_weakness_payload(active_study: StudyTrackerService, mistake_id: str, confirm: bool) -> str:
    """Resolve one weakness mistake record when confirmed.

    Args:
        active_study: Study tracker service.
        mistake_id: Mistake record UUID.
        confirm: Must be True to resolve the mistake.

    Returns:
        JSON confirmation warning or status message.
    """
    if not confirm:
        return confirm_warning(
            f"Action not confirmed. Pass confirm=True to mark mistake {mistake_id} as resolved."
        )
    if active_study.resolve_weakness(mistake_id):
        return f"Mistake {mistake_id} successfully marked as resolved."
    return f"Mistake {mistake_id} not found."


def _register_resolve_weakness_tool(mcp: MCPServer, active_study: StudyTrackerService) -> None:
    """Register the resolve_weakness_mistake MCP tool.

    Args:
        mcp: MCPServer instance.
        active_study: Study tracker service.
    """

    @mcp.tool()
    def resolve_weakness_mistake(mistake_id: str, confirm: bool = False) -> str:
        """Mark a weakness mistake question as resolved/mastered (requires confirm=True).

        Args:
            mistake_id: Mistake record UUID.
            confirm: Must be explicitly set to True to resolve the mistake.

        Returns:
            Status message.
        """
        return _resolve_weakness_payload(active_study, mistake_id, confirm)


def _register_weakness_read_tool(mcp: MCPServer, active_study: StudyTrackerService) -> None:
    """Register get_weaknesses tool.

    Args:
        mcp: MCPServer instance.
        active_study: Study tracker service.
    """

    @mcp.tool()
    def get_weaknesses(course_code: str, lecture_no: int | None = None, only_unresolved: bool = True) -> str:
        """Retrieve student mistake questions from the weakness notebook.

        Args:
            course_code: Course identifier (e.g. 'BIO101').
            lecture_no: Optional sequence number filter.
            only_unresolved: If True, only returns mistakes not yet mastered.

        Returns:
            JSON string containing wrong questions, answers, and academic rationales.
        """
        return _get_weaknesses_payload(active_study, course_code, lecture_no, only_unresolved)


def _register_guide_tools(mcp: MCPServer) -> None:
    """Register read-only naming and usage guide tools.

    Args:
        mcp: MCPServer instance.
    """

    @mcp.tool()
    def get_naming_guide() -> str:
        """Explain how artifacts are named on Gemini Notebook and locally (read-only).

        Returns:
            JSON string with naming rules and one row per artifact type.
        """
        return json.dumps(naming_guide(), ensure_ascii=False, indent=2)

    @mcp.tool()
    def get_usage_guide() -> str:
        """Explain how to use the studio and an effective study routine (read-only).

        Returns:
            JSON string with sections of headings and steps.
        """
        return json.dumps(usage_guide(), ensure_ascii=False, indent=2)


def _register_option_and_regen_tools(mcp: MCPServer, active_service: BatchStudioService) -> None:
    """Register course option read/write and versioned regeneration tools.

    Args:
        mcp: MCPServer instance.
        active_service: Orchestrator service.
    """
    register_course_option_tools(mcp, active_service)
    _register_regenerate_tool(mcp, active_service)


def _register_regenerate_tool(mcp: MCPServer, active_service: BatchStudioService) -> None:
    """Register regenerate_artifact tool.

    Args:
        mcp: MCPServer instance.
        active_service: Orchestrator service.
    """

    @mcp.tool()
    def regenerate_artifact(
        code: str, artifact_type: str, lecture_no: int | None = None, confirm: bool = False
    ) -> str:
        """Enqueue a new version (v2, v3, ...) of one artifact; older versions are kept (requires confirm).

        Args:
            code: Course code.
            artifact_type: Artifact type value, e.g. 'infographic'.
            lecture_no: Lecture number, or None for a course-wide artifact.
            confirm: Must be True to enqueue (this spends Gemini Notebook quota).

        Returns:
            JSON string with the new job id and version, or a confirmation warning.
        """
        return _regenerate_artifact_payload(active_service, code, artifact_type, (lecture_no, confirm))


def register_settings_and_study_tools(
    mcp: MCPServer, active_service: BatchStudioService, active_study: StudyTrackerService
) -> None:
    """Register study tracking, guide, option, regeneration, and selection MCP tools.

    Args:
        mcp: MCPServer instance.
        active_service: Orchestrator service.
        active_study: Study tracker service.
    """
    _register_study_tools(mcp, active_study)
    _register_guide_tools(mcp)
    _register_option_and_regen_tools(mcp, active_service)
    register_selection_tools(mcp, active_service)
    register_course_profile_tool(mcp, active_service)
