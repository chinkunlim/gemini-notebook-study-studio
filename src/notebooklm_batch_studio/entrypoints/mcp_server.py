"""Model Context Protocol (MCP) server for Gemini Notebook 學習工作室.

Exposes tools for Agent pairing (Claude Code, Antigravity, OpenCode, Open WebUI)
to monitor course progress, preview imports, enqueue batches, view quizzes, and retry jobs.
Mutating operations strictly enforce the `confirm: bool` safety protocol.
"""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

from mcp.server.mcpserver import MCPServer

from notebooklm_batch_studio.adapters.fonts.google_fonts import GoogleFontsClient
from notebooklm_batch_studio.adapters.pdf_textbook import PypdfTextbookTools
from notebooklm_batch_studio.config.logging_setup import setup_logging
from notebooklm_batch_studio.config.settings import AppConfig, load_config
from notebooklm_batch_studio.domain.exceptions import AuthExpiredError
from notebooklm_batch_studio.entrypoints.composition import build_core_services
from notebooklm_batch_studio.entrypoints.mcp_course_settings import register_course_settings_tools
from notebooklm_batch_studio.entrypoints.mcp_extensions import register_literature_and_note_tools
from notebooklm_batch_studio.entrypoints.mcp_fonts import register_font_tools
from notebooklm_batch_studio.entrypoints.mcp_job_prompts import register_job_prompt_tools
from notebooklm_batch_studio.entrypoints.mcp_learning import register_learning_tools
from notebooklm_batch_studio.entrypoints.mcp_obsidian_sync import register_obsidian_sync_tools
from notebooklm_batch_studio.entrypoints.mcp_preferences import register_preferences_tools
from notebooklm_batch_studio.entrypoints.mcp_qa_notes import (
    register_qa_notes_tools,
    register_remote_artifact_tools,
)
from notebooklm_batch_studio.entrypoints.mcp_queue_tools import (
    register_queue_tools,
    register_retry_tool,
    register_sync_and_prompt_tools,
)
from notebooklm_batch_studio.entrypoints.mcp_studio_tools import register_settings_and_study_tools
from notebooklm_batch_studio.entrypoints.mcp_study_plan import register_study_plan_tools
from notebooklm_batch_studio.entrypoints.mcp_toolsets import apply_toolset
from notebooklm_batch_studio.services.font_service import FontService
from notebooklm_batch_studio.services.learning_service import LearningService
from notebooklm_batch_studio.services.orchestrator import BatchStudioService
from notebooklm_batch_studio.services.study_plan_service import StudyPlanService
from notebooklm_batch_studio.services.study_service import StudyTrackerService

logger = logging.getLogger(__name__)


async def _add_courses_payload(
    active_service: BatchStudioService, folders: list[str], profile: str, confirm: bool
) -> str:
    """Preview or register course folders depending on confirmation flag.

    Args:
        active_service: Orchestrator service.
        folders: List of candidate folder paths.
        profile: Selected generation profile string.
        confirm: Explicit confirmation flag.

    Returns:
        JSON string response.
    """
    if not confirm:
        preview = await active_service.preview_course_folders(folders, pdf_tools=PypdfTextbookTools())
        return json.dumps(
            {
                "confirmed": False,
                "warning": "Action not confirmed. Set confirm=True to persist and enqueue.",
                "preview": preview,
            },
            ensure_ascii=False,
            indent=2,
        )
    registered = active_service.add_course_folders(folders, profile=profile, pdf_tools=PypdfTextbookTools())
    return json.dumps(
        {
            "confirmed": True,
            "message": f"Successfully registered {len(registered)} courses.",
            "courses": registered,
        },
        ensure_ascii=False,
        indent=2,
    )


def _register_course_list_and_quota_tools(mcp: MCPServer, active_service: BatchStudioService) -> None:
    """Register list_courses and get_notebooklm_quota tools.

    Args:
        mcp: MCPServer instance.
        active_service: Orchestrator service.
    """

    @mcp.tool()
    def list_courses() -> str:
        """List all registered courses, progress completion, and Gemini Notebook links.

        Returns:
            JSON string containing course summaries.
        """
        return json.dumps(active_service.get_courses_summary(), ensure_ascii=False, indent=2)

    @mcp.tool()
    async def get_notebooklm_quota() -> str:
        """Read the live Gemini Notebook usage meter and account limits (read-only).

        Returns:
            JSON string with 5-hour/weekly window usage and account limits.
        """
        try:
            data = {"signed_in": True, **await active_service.get_notebooklm_quota()}
            return json.dumps(data, ensure_ascii=False, indent=2)
        except AuthExpiredError as exc:
            return json.dumps({"signed_in": False, "detail": str(exc), "windows": []}, ensure_ascii=False)
        except Exception as exc:
            logger.warning("mcp_server: handled error: %s", exc, exc_info=True)
            return json.dumps({"error": str(exc)}, ensure_ascii=False)


def _register_course_status_tool(mcp: MCPServer, active_service: BatchStudioService) -> None:
    """Register get_course_status tool.

    Args:
        mcp: MCPServer instance.
        active_service: Orchestrator service.
    """

    @mcp.tool()
    def get_course_status(course_code: str) -> str:
        """Get lecture breakdown and artifact generation state for a course.

        Args:
            course_code: Course code identifier (e.g. 'BIO101').

        Returns:
            JSON string containing course details and job records.
        """
        try:
            return json.dumps(active_service.get_course_detail(course_code), ensure_ascii=False, indent=2)
        except Exception as exc:
            logger.warning("mcp_server: handled error: %s", exc, exc_info=True)
            return json.dumps({"error": str(exc)}, ensure_ascii=False)


def _register_quiz_read_tool(mcp: MCPServer, active_service: BatchStudioService) -> None:
    """Register get_quiz read tool.

    Args:
        mcp: MCPServer instance.
        active_service: Orchestrator service.
    """

    @mcp.tool()
    def get_quiz(
        course_code: str, lecture_no: int, variant: str = "1-基礎", with_answers: bool = False
    ) -> str:
        """Retrieve generated quiz questions for a lecture.

        Args:
            course_code: Course identifier.
            lecture_no: Sequence number of lecture.
            variant: Quiz variant ('1-基礎', '2-理解', '3-模擬考').
            with_answers: If False, question sheet only; if True, includes rationales and answers.

        Returns:
            Markdown text of the quiz.
        """
        try:
            res = active_service.get_quiz_content(course_code, lecture_no, variant, with_answers=with_answers)
            return str(res["markdown"])
        except Exception as exc:
            logger.warning("mcp_server: handled error: %s", exc, exc_info=True)
            return f"Error retrieving quiz: {exc}"


def _register_artifact_list_tool(mcp: MCPServer, active_service: BatchStudioService) -> None:
    """Register get_artifact_files read tool.

    Args:
        mcp: MCPServer instance.
        active_service: Orchestrator service.
    """

    @mcp.tool()
    def get_artifact_files(course_code: str, lecture_no: int | None = None) -> str:
        """List generated deliverable files present on disk for a course.

        Args:
            course_code: Course identifier.
            lecture_no: Optional sequence number to filter files by lecture.

        Returns:
            JSON string of file records and download paths.
        """
        files = active_service.list_artifact_files(course_code, lecture_no=lecture_no)
        return json.dumps(files, ensure_ascii=False, indent=2)


def _register_import_tools(mcp: MCPServer, active_service: BatchStudioService) -> None:
    """Register course import and preview tools.

    Args:
        mcp: MCPServer instance.
        active_service: Orchestrator service.
    """

    @mcp.tool()
    async def preview_add_courses(folders: list[str]) -> str:
        """Preview lecture extraction and workload estimation for course folders.

        Args:
            folders: List of filesystem paths to candidate course folders.

        Returns:
            JSON string describing detected lectures and estimated jobs.
        """
        preview = await active_service.preview_course_folders(folders)
        return json.dumps(preview, ensure_ascii=False, indent=2)

    @mcp.tool()
    async def add_courses(folders: list[str], profile: str = "full", confirm: bool = False) -> str:
        """Register course folders and enqueue generation jobs (requires confirm=True).

        Args:
            folders: List of filesystem paths to course folders.
            profile: Artifact profile ('full', 'quiz-only', 'exam-prep').
            confirm: Must be explicitly set to True to execute database modifications.

        Returns:
            Result summary or confirmation preview message.
        """
        return await _add_courses_payload(active_service, folders, profile, confirm)


def _resolve_mcp_services(
    service: BatchStudioService | None, cfg: AppConfig, overrides: dict[str, Any]
) -> dict[str, Any]:
    """Resolve explicit or database-backed service instances for MCP tool registration.

    Args:
        service: Optional pre-configured BatchStudioService instance.
        cfg: Resolved AppConfig instance.
        overrides: Optional injected services (`study_service`, `study_plan`, `learning`, `preferences`,
            and `fonts`).

    Returns:
        Dictionary with `service`, `study_service`, `study_plan`, `learning`, `preferences`, and `fonts`.
    """
    core = build_core_services(cfg, **{**overrides, "service": service})  # SPEC-032 R21: same as HTTP
    return {
        "service": core.service,
        "study_service": core.study_service,
        "study_plan": core.study_plan,
        "learning": core.learning,
        "preferences": core.preferences,
        "qa_notes": core.qa_notes,
        "fonts": overrides.get("fonts"),
        "gemini_auth": overrides.get("gemini_auth"),
    }


def _register_study_aid_tools(
    mcp: MCPServer, study_plan: StudyPlanService | None, learning: LearningService | None
) -> None:
    """Register the study-plan and learning-aid tools when those services exist.

    Args:
        mcp: MCPServer instance.
        study_plan: Study-plan service, or None.
        learning: Learning service, or None.
    """
    if study_plan is not None:
        register_study_plan_tools(mcp, study_plan)
    if learning is not None:
        register_learning_tools(mcp, learning)


def build_mcp_server(service: BatchStudioService | None = None, **services: Any) -> MCPServer:
    """Build and configure the MCPServer instance with all batch studio tools.

    Args:
        service: Optional pre-configured BatchStudioService instance.
        **services: Optional `study_service`, `config`, `study_plan`, `learning`, `preferences`, `fonts`.

    Returns:
        Configured MCPServer with registered tool handlers.
    """
    cfg: AppConfig = services.get("config") or load_config()
    resolved = _resolve_mcp_services(service, cfg, services)
    active_service: BatchStudioService = resolved["service"]
    active_study: StudyTrackerService = resolved["study_service"]

    mcp = MCPServer("notebooklm-batch-studio")
    _register_course_list_and_quota_tools(mcp, active_service)
    _register_course_status_tool(mcp, active_service)
    _register_quiz_read_tool(mcp, active_service)
    _register_artifact_list_tool(mcp, active_service)
    _register_import_tools(mcp, active_service)
    register_queue_tools(mcp, active_service)
    register_retry_tool(mcp, active_service)
    register_sync_and_prompt_tools(mcp, active_service)
    register_obsidian_sync_tools(mcp, active_service)
    register_settings_and_study_tools(mcp, active_service, active_study)
    register_course_settings_tools(mcp, active_service)
    register_job_prompt_tools(mcp, active_service)
    _register_study_aid_tools(mcp, resolved.get("study_plan"), resolved.get("learning"))
    if resolved.get("preferences") is not None:
        register_preferences_tools(mcp, resolved["preferences"])
    if resolved.get("qa_notes") is not None:
        register_qa_notes_tools(mcp, resolved["qa_notes"])
    register_remote_artifact_tools(mcp, active_service)
    register_font_tools(mcp, resolved.get("fonts") or FontService(cfg.fonts_dir, GoogleFontsClient()))
    register_literature_and_note_tools(mcp, cfg, resolved)
    return mcp


def main(toolset: str | None = None) -> None:
    """Run the MCP server over stdio for Agent connections.

    Args:
        toolset: "full" (default) or "study" (SPEC-032 R20); falls back to the MCP_TOOLSET setting.
    """
    config = load_config()
    setup_logging(config.log_level, config.logs_dir if config.log_to_file else None)
    logger.info("Starting MCP stdio server for notebooklm-batch-studio")
    server = build_mcp_server(config=config)
    apply_toolset(server, toolset or config.mcp_toolset)
    asyncio.run(server.run_stdio_async())


if __name__ == "__main__":
    main()
