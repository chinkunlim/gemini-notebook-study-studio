"""MCP tools for moving all study data between installations (SPEC-036 R4)."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import TYPE_CHECKING

from notebooklm_batch_studio.adapters.db.migrate import known_revisions, upgrade_to_head
from notebooklm_batch_studio.adapters.private_dir import secure_tree
from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.entrypoints.mcp_confirm import confirm_warning
from notebooklm_batch_studio.services.data_import import import_all, preview_import
from notebooklm_batch_studio.services.data_transfer import (
    ExportOptions,
    export_all,
    export_candidates,
    export_folder,
    resolve_candidate,
)

if TYPE_CHECKING:
    from mcp.server.mcpserver import MCPServer

logger = logging.getLogger(__name__)


def _dump(data: object) -> str:
    """JSON for a tool answer.

    Args:
        data: Value.

    Returns:
        JSON text.
    """
    return json.dumps(data, ensure_ascii=False, default=str)


def register_data_transfer_tools(mcp: MCPServer, cfg: AppConfig) -> None:
    """Register list / export / preview / import tools.

    Args:
        mcp: MCPServer instance.
        cfg: Application configuration.
    """

    @mcp.tool(name="list_data_exports")
    def list_data_exports_tool() -> str:
        """List export files that can be imported (DATA_DIR/exports, ~/Downloads, ~/Desktop).

        Returns:
            JSON with `exports`.
        """
        return _dump({"exports": export_candidates(cfg), "folder": str(export_folder(cfg))})

    _register_export_tool(mcp, cfg)
    _register_import_tools(mcp, cfg)
    logger.debug("Registered data transfer MCP tools")


def _register_export_tool(mcp: MCPServer, cfg: AppConfig) -> None:
    """Register `export_all_data`.

    Args:
        mcp: MCPServer instance.
        cfg: Application configuration.
    """

    @mcp.tool(name="export_all_data")
    def export_all_data_tool(
        include_deleted: bool = False, include_logs: bool = False, confirm: bool = False
    ) -> str:
        """Export all study data (database and study files) into DATA_DIR/exports. Sign-in data is never
        included from MCP.

        Args:
            include_deleted: Also deleted/.
            include_logs: Also logs/.
            confirm: Must be True (writes a large file).

        Returns:
            JSON with the new export's path, files and bytes.
        """
        if not confirm:
            return confirm_warning("Pass confirm=True to write the export file.")
        opts = ExportOptions(include_deleted=include_deleted, include_logs=include_logs)
        try:
            return _dump({"confirmed": True, **export_all(cfg, export_folder(cfg), opts)})
        except ValueError as exc:
            return _dump({"confirmed": True, "error": str(exc)})


def _register_import_tools(mcp: MCPServer, cfg: AppConfig) -> None:
    """Register preview / import tools.

    Args:
        mcp: MCPServer instance.
        cfg: Application configuration.
    """

    @mcp.tool(name="preview_data_import")
    def preview_data_import_tool(path: str) -> str:
        """Describe an export (from list_data_exports) and whether this installation can receive it.

        Args:
            path: Export file path from list_data_exports.

        Returns:
            JSON summary with `can_import` and `reasons`.
        """
        try:
            return _dump(preview_import(cfg, resolve_candidate(cfg, path), known_revisions()))
        except ValueError as exc:
            return _dump({"error": str(exc)})

    _register_import_tool(mcp, cfg)


def _register_import_tool(mcp: MCPServer, cfg: AppConfig) -> None:
    """Register `import_all_data`.

    Args:
        mcp: MCPServer instance.
        cfg: Application configuration.
    """

    @mcp.tool(name="import_all_data")
    def import_all_data_tool(path: str, confirm: bool = False) -> str:
        """Import an export into this new installation (only when it has no courses yet).

        Args:
            path: Export file path from list_data_exports.
            confirm: Must be True (writes the database and study folders).

        Returns:
            JSON with files copied, paths rewritten and the post-import check.
        """
        if not confirm:
            return confirm_warning("Pass confirm=True to import into this installation.", path=path)
        try:
            result = import_all(cfg, resolve_candidate(cfg, path), upgrade_to_head, known_revisions())
        except ValueError as exc:
            return _dump({"confirmed": True, "error": str(exc)})
        secure_tree(Path(cfg.notebooklm_home))
        return _dump({"confirmed": True, **result})
