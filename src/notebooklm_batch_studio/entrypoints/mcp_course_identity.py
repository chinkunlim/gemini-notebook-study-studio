"""MCP tools for course identity: archive, rename code, display name and adopt existing outputs (SPEC-014,
SPEC-016).
"""

from __future__ import annotations

import json
import logging
from typing import TYPE_CHECKING, Any

from notebooklm_batch_studio.adapters.db.course_identity_repo import CourseIdentityRepository
from notebooklm_batch_studio.adapters.db.repository import CourseRepository, QueueRepository
from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.entrypoints.mcp_confirm import confirm_warning
from notebooklm_batch_studio.services.adopt_outputs import AdoptOutputsService
from notebooklm_batch_studio.services.course_display_name import set_course_display_name as _set_display_name
from notebooklm_batch_studio.services.course_lifecycle import CourseLifecycleService

if TYPE_CHECKING:
    from mcp.server.mcpserver import MCPServer

logger = logging.getLogger(__name__)


def dump_json(payload: Any) -> str:
    """Serialize MCP response payload to a formatted UTF-8 JSON string.

    Args:
        payload: JSON-serializable response mapping or value.

    Returns:
        UTF-8 JSON string.
    """
    return json.dumps(payload, ensure_ascii=False, indent=2)


def _lifecycle(cfg: AppConfig, db: Any) -> CourseLifecycleService:
    """Construct `CourseLifecycleService` bound to `cfg` and DB session `db`.

    Args:
        cfg: Application configuration.
        db: Active SQLAlchemy session.

    Returns:
        Configured `CourseLifecycleService`.
    """
    return CourseLifecycleService(
        CourseRepository(db), QueueRepository(db), CourseIdentityRepository(db), cfg
    )


def register_archive_tool(mcp: MCPServer, cfg: AppConfig, session_factory: Any) -> None:
    """Register `set_course_archived` MCP tool with `confirm` guard.

    Args:
        mcp: MCPServer instance.
        cfg: Application configuration.
        session_factory: SQLAlchemy session factory.
    """

    @mcp.tool()
    def set_course_archived(code: str, archived: bool, confirm: bool = False) -> str:
        """Archive or restore a course without touching local study files (requires confirm=True).

        Args:
            code: Course identifier.
            archived: True to archive, False to restore to active.
            confirm: Must be True to modify course status.

        Returns:
            JSON confirmation payload or updated status dictionary.
        """
        if not confirm:
            return confirm_warning(
                "Pass confirm=True to change course archive status.", code=code, archived=archived
            )
        with session_factory() as db:
            svc = _lifecycle(cfg, db)
            res = svc.archive(code) if archived else svc.restore(code)
        return dump_json({"confirmed": True, **res})


def register_rename_tool(mcp: MCPServer, cfg: AppConfig, session_factory: Any) -> None:
    """Register `rename_course_code` MCP tool with `confirm` guard.

    Args:
        mcp: MCPServer instance.
        cfg: Application configuration.
        session_factory: SQLAlchemy session factory.
    """

    @mcp.tool()
    def rename_course_code(code: str, new_code: str, dry_run: bool = True, confirm: bool = False) -> str:
        """Preview (`dry_run=True`) or apply transactional course-code rename (requires confirm=True).

        Args:
            code: Current course code.
            new_code: Replacement course code.
            dry_run: Preview counts without changing DB or files when True.
            confirm: Must be True to proceed.

        Returns:
            JSON confirmation payload or rename counts summary.
        """
        if not confirm:
            return confirm_warning(
                "Pass confirm=True to run course-code rename.", code=code, new_code=new_code, dry_run=dry_run
            )
        with session_factory() as db:
            res = _lifecycle(cfg, db).rename(code, new_code, dry_run=dry_run)
        return dump_json({"confirmed": True, **res})


def register_adopt_outputs_tool(mcp: MCPServer, cfg: AppConfig, session_factory: Any) -> None:
    """Register `adopt_existing_outputs` MCP tool with `confirm` guard.

    Args:
        mcp: MCPServer instance.
        cfg: Application configuration.
        session_factory: SQLAlchemy session factory.
    """

    @mcp.tool()
    def adopt_existing_outputs(code: str, dry_run: bool = True, confirm: bool = False) -> str:
        """Preview (`dry_run=True`) or adopt existing local NotebookLM files into `done` jobs.

        Args:
            code: Registered course identifier.
            dry_run: Preview matches without modifying DB when True.
            confirm: Must be True to proceed.

        Returns:
            JSON confirmation payload or adoption summary.
        """
        if not confirm:
            return confirm_warning(
                "Pass confirm=True to run adopt_existing_outputs.", code=code, dry_run=dry_run
            )
        with session_factory() as db:
            res = AdoptOutputsService(cfg, CourseRepository(db), QueueRepository(db)).adopt_existing_outputs(
                code, dry_run=dry_run
            )
        return dump_json({"confirmed": True, **res})


def register_display_name_tool(mcp: MCPServer, session_factory: Any) -> None:
    """Register `set_course_display_name` MCP tool with `confirm` guard (Refs: SPEC-016).

    Args:
        mcp: MCPServer instance.
        session_factory: SQLAlchemy session factory.
    """

    @mcp.tool()
    def set_course_display_name(code: str, name: str, confirm: bool = False) -> str:
        """Change only a course's display name; code, subject, folder and notebook stay unchanged.

        Args:
            code: Registered course identifier.
            name: New display name.
            confirm: Must be True to proceed.

        Returns:
            JSON confirmation payload or `{code, name}`.
        """
        if not confirm:
            return confirm_warning(
                "Pass confirm=True to rename the course display name.", code=code, name=name
            )
        with session_factory() as db:
            res = _set_display_name(CourseRepository(db), code, name)
        return dump_json({"confirmed": True, **res})
