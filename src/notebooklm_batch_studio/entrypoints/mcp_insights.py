"""MCP tools for learning insights, feature usage, learning data export, deleted/ retention and the
database check (SPEC-031 R13, R21–R24, R29)."""

from __future__ import annotations

import json
import logging
from datetime import datetime
from typing import TYPE_CHECKING, Any

from notebooklm_batch_studio.adapters.db.learning_data_repository import LearningDataRepository
from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.entrypoints.mcp_confirm import confirm_warning
from notebooklm_batch_studio.services import learning_data_actions as actions

if TYPE_CHECKING:
    from mcp.server.mcpserver import MCPServer

logger = logging.getLogger(__name__)


def _dumps(payload: Any) -> str:
    """JSON-encode a payload for MCP.

    Args:
        payload: Value.

    Returns:
        JSON string.
    """
    return json.dumps(payload, ensure_ascii=False, default=str)


def _repo_runner(session_factory: Any) -> Any:
    """Build a helper that runs `fn(repo, *args)` inside a session.

    Args:
        session_factory: SQLAlchemy sessionmaker.

    Returns:
        The helper.
    """

    def with_repo(fn: Any, *args: Any) -> Any:
        """Run `fn(repo, *args)` in a session.

        Args:
            fn: Payload builder.
            *args: Extra arguments.

        Returns:
            Its result.
        """
        with session_factory() as db:
            return fn(LearningDataRepository(db), *args)

    return with_repo


def register_insights_tools(mcp: MCPServer, cfg: AppConfig, session_factory: Any) -> None:
    """Register the learning-data tools (insights and usage, then data care).

    Args:
        mcp: MCPServer instance.
        cfg: Application configuration.
        session_factory: SQLAlchemy sessionmaker.
    """
    with_repo = _repo_runner(session_factory)
    _register_learning_tools(mcp, with_repo)
    _register_data_care_tools(mcp, cfg, with_repo)
    _register_retention_tools(mcp, cfg)


def _register_learning_tools(mcp: MCPServer, with_repo: Any) -> None:
    """Register get_insights and get_feature_usage.

    Args:
        mcp: MCPServer instance.
        with_repo: Runs a payload builder with the repository.
    """

    @mcp.tool(name="get_insights")
    def get_insights_tool() -> str:
        """Lectures studied per week (last 4 weeks), second-attempt quiz gain and study streak.

        Returns:
            JSON insights.
        """
        return _dumps(with_repo(actions.insights_payload))

    @mcp.tool(name="set_learning_goals")
    def set_learning_goals_tool(
        weekly_lectures: float | None = None, gain: float | None = None, confirm: bool = False
    ) -> str:
        """Set learning goals: lectures per week (1–50) and second-attempt improvement in points (1–100).

        Args:
            weekly_lectures: Lectures per week.
            gain: Points of improvement.
            confirm: Must be True to save; otherwise only the planned change is returned (RULE-CORE-013).

        Returns:
            JSON insights with goals and progress, or the unconfirmed preview.
        """
        if not confirm:
            return confirm_warning(
                "Action not confirmed. Pass confirm=True to save these learning goals.",
                weekly_lectures=weekly_lectures,
                gain=gain,
            )
        return _dumps(with_repo(actions.goals_payload, weekly_lectures, gain))

    @mcp.tool(name="get_feature_usage")
    def get_feature_usage_tool() -> str:
        """Local page usage counts and the features unused for 30 days.

        Returns:
            JSON usage.
        """
        return _dumps(with_repo(actions.usage_payload))


def _register_data_care_tools(mcp: MCPServer, cfg: AppConfig, with_repo: Any) -> None:
    """Register the export and database check tools.

    Args:
        mcp: MCPServer instance.
        cfg: Application configuration.
        with_repo: Runs a payload builder with the repository.
    """

    @mcp.tool(name="export_learning_data")
    def export_learning_data_tool() -> str:
        """Write quizzes, mistakes, reviews and finished steps as a CSV zip into scratch/outputs/.

        Returns:
            JSON with the zip path.
        """
        target = cfg.scratch_kind_dir("outputs") / f"learning-data-{datetime.now():%Y%m%d-%H%M%S}.zip"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(with_repo(actions.export_zip))
        return _dumps({"path": str(target)})

    @mcp.tool(name="check_database")
    def check_database_tool() -> str:
        """Run the SQLite integrity check and make a backup into DATA_DIR/backups/ now.

        Returns:
            JSON result.
        """
        return _dumps(actions.db_check_payload(cfg))


def _register_retention_tools(mcp: MCPServer, cfg: AppConfig) -> None:
    """Register the deleted/ retention tools (list, and purge with confirm).

    Args:
        mcp: MCPServer instance.
        cfg: Application configuration.
    """

    @mcp.tool(name="list_expired_deleted")
    def list_expired_deleted_tool() -> str:
        """Entries of DATA_DIR/deleted/ older than 90 days, with sizes.

        Returns:
            JSON listing.
        """
        return _dumps(actions.retention_payload(cfg))

    @mcp.tool(name="purge_expired_deleted")
    def purge_expired_deleted_tool(names: list[str], confirm: bool = False) -> str:
        """Permanently delete chosen expired entries of deleted/ (cannot be undone).

        Args:
            names: Entry names from `list_expired_deleted`.
            confirm: Must be True; ask the user first.

        Returns:
            JSON result.
        """
        if not confirm:
            return confirm_warning(
                "永久刪除無法復原：請先列出項目、讓使用者確認後再帶 confirm=True。", names=names
            )
        return _dumps(actions.purge_payload(cfg, names, True))
