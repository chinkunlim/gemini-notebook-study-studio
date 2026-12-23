"""MCP tools for the generation queue: start, pause, retry, remote sync and per-job prompts (SPEC-003,
SPEC-030 R8).
"""

from __future__ import annotations

import json
import logging

from mcp.server.mcpserver import MCPServer

from notebooklm_batch_studio.entrypoints.mcp_confirm import confirm_warning
from notebooklm_batch_studio.services.orchestrator import BatchStudioService

logger = logging.getLogger(__name__)


async def _sync_remote_payload(active_service: BatchStudioService, course_code: str, confirm: bool) -> str:
    """Synchronize remote Gemini Notebook artifacts when confirmed.

    Args:
        active_service: Orchestrator service.
        course_code: Course identifier.
        confirm: Explicit confirmation flag.

    Returns:
        JSON string response.
    """
    if not confirm:
        return confirm_warning(
            f"Action not confirmed. Pass confirm=True to sync remote Gemini Notebook "
            f"artifacts for course '{course_code}'."
        )
    try:
        res = await active_service.remote_ops.sync_course_artifacts(course_code)
        return json.dumps(res, ensure_ascii=False, indent=2)
    except Exception as exc:
        logger.warning("mcp_queue_tools: handled error: %s", exc, exc_info=True)
        return json.dumps({"error": str(exc)}, ensure_ascii=False)


def _refine_prompts_payload(active_service: BatchStudioService, course_code: str, confirm: bool) -> str:
    """Refine pending job prompts with Ollama when confirmed.

    Args:
        active_service: Orchestrator service.
        course_code: Course identifier.
        confirm: Explicit confirmation flag.

    Returns:
        JSON string response.
    """
    if not confirm:
        return confirm_warning(
            f"Action not confirmed. Pass confirm=True to refine prompts using "
            f"Ollama for course '{course_code}'."
        )
    try:
        count = active_service.remote_ops.refine_course_prompts_with_ollama(course_code)
        return json.dumps(
            {
                "course_code": course_code,
                "refined_count": count,
                "message": f"Successfully refined {count} prompts using Ollama.",
            },
            ensure_ascii=False,
            indent=2,
        )
    except Exception as exc:
        logger.warning("mcp_queue_tools: handled error: %s", exc, exc_info=True)
        return json.dumps({"error": str(exc)}, ensure_ascii=False)


def register_queue_tools(mcp: MCPServer, active_service: BatchStudioService) -> None:
    """Register queue start and pause control tools.

    Args:
        mcp: MCPServer instance.
        active_service: Orchestrator service.
    """

    @mcp.tool()
    def start_queue(confirm: bool = False) -> str:
        """Start parallel worker task queue (requires confirm=True).

        Args:
            confirm: Must be explicitly set to True to start execution.

        Returns:
            Action result description.
        """
        if not confirm:
            return confirm_warning("Action not confirmed. Pass confirm=True to start worker processing.")
        active_service.start_queue()
        return "Worker queue started successfully."

    @mcp.tool()
    def pause_queue(confirm: bool = False) -> str:
        """Pause worker task execution (requires confirm=True).

        Args:
            confirm: Must be explicitly set to True to pause execution.

        Returns:
            Action result description or confirmation JSON.
        """
        if not confirm:
            return confirm_warning("Action not confirmed. Pass confirm=True to pause worker processing.")
        active_service.pause_queue()
        return "Worker queue paused successfully."


def register_retry_tool(mcp: MCPServer, active_service: BatchStudioService) -> None:
    """Register the retry_item MCP tool.

    Args:
        mcp: MCPServer instance.
        active_service: Orchestrator service.
    """

    @mcp.tool()
    def retry_item(job_id: str, confirm: bool = False) -> str:
        """Reset a failed task back to pending (requires confirm=True).

        Args:
            job_id: Task UUID to retry.
            confirm: Must be explicitly set to True to perform the retry.

        Returns:
            Action result message or confirmation JSON.
        """
        if not confirm:
            return confirm_warning(f"Action not confirmed. Pass confirm=True to retry job {job_id}.")
        if active_service.retry_job(job_id):
            return f"Job {job_id} successfully reset to pending."
        return f"Job {job_id} not found."


def register_sync_and_prompt_tools(mcp: MCPServer, active_service: BatchStudioService) -> None:
    """Register remote sync and Ollama prompt refinement tools.

    Args:
        mcp: MCPServer instance.
        active_service: Orchestrator service.
    """

    @mcp.tool()
    async def sync_course_remote_artifacts(course_code: str, confirm: bool = False) -> str:
        """Synchronize manually generated Gemini Notebook artifacts to local storage (needs confirm=True).

        Args:
            course_code: Course identifier (e.g. 'BIO101').
            confirm: Must be set to True to execute remote download and database registration.

        Returns:
            JSON string describing synchronized items and count.
        """
        return await _sync_remote_payload(active_service, course_code, confirm)

    @mcp.tool()
    def refine_prompts_with_ollama(course_code: str, confirm: bool = False) -> str:
        """Refine pending job prompts for a course using Ollama (requires confirm=True).

        Args:
            course_code: Course identifier (e.g. 'BIO101').
            confirm: Must be True to execute Ollama prompt refinement.

        Returns:
            JSON string with updated job count.
        """
        return _refine_prompts_payload(active_service, course_code, confirm)

    _register_notebook_link_tools(mcp, active_service)


def _register_notebook_link_tools(mcp: MCPServer, active_service: BatchStudioService) -> None:
    """Register `find_similar_notebooks` (and, via a helper, `link_course_notebook`).

    Args:
        mcp: MCPServer instance.
        active_service: Orchestrator service.
    """

    @mcp.tool()
    async def find_similar_notebooks(course_code: str) -> str:
        """List remote Gemini Notebooks ranked by similarity to a course.

        Args:
            course_code: Course identifier (e.g. '115-1_CP90000').

        Returns:
            JSON string with `course_code`, `current_notebook_id`, and ranked `notebooks`.
        """
        try:
            res = await active_service.remote_ops.find_similar_notebooks(course_code)
            return json.dumps(res, ensure_ascii=False, indent=2)
        except Exception as exc:
            logger.warning("mcp_queue_tools: find_similar_notebooks error: %s", exc, exc_info=True)
            return json.dumps({"error": str(exc)}, ensure_ascii=False)

    _register_link_course_notebook(mcp, active_service)


def _register_link_course_notebook(mcp: MCPServer, active_service: BatchStudioService) -> None:
    """Register `link_course_notebook`.

    Args:
        mcp: MCPServer instance.
        active_service: Orchestrator service.
    """

    @mcp.tool()
    async def link_course_notebook(
        course_code: str, notebook_id: str, sync_artifacts: bool = False, confirm: bool = False
    ) -> str:
        """Link an existing remote Gemini Notebook to a course (requires confirm=True).

        Args:
            course_code: Course identifier (e.g. '115-1_CP90000').
            notebook_id: Target Gemini Notebook ID.
            sync_artifacts: Whether to also download existing remote artifacts.
            confirm: Must be True to modify the course's linked notebook.

        Returns:
            JSON string with link result and optional sync summary.
        """
        if not confirm:
            return confirm_warning(
                f"Action not confirmed. Pass confirm=True to link notebook '{notebook_id}' "
                f"to course '{course_code}'."
            )
        try:
            res = await active_service.remote_ops.link_course_notebook(
                course_code, notebook_id, sync_artifacts=sync_artifacts
            )
            return json.dumps(res, ensure_ascii=False, indent=2)
        except Exception as exc:
            logger.warning("mcp_queue_tools: link_course_notebook error: %s", exc, exc_info=True)
            return json.dumps({"error": str(exc)}, ensure_ascii=False)
