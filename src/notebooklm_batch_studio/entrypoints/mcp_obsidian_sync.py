"""MCP tools for manual selective Obsidian / iCloud note sync (SPEC-041)."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import TYPE_CHECKING

from notebooklm_batch_studio.entrypoints.mcp_confirm import confirm_warning
from notebooklm_batch_studio.services.obsidian_sync import list_sync_candidates, sync_selected_notes

if TYPE_CHECKING:
    from mcp.server.mcpserver import MCPServer

    from notebooklm_batch_studio.services.orchestrator import BatchStudioService

logger = logging.getLogger(__name__)


def register_obsidian_sync_tools(mcp: MCPServer, active_service: BatchStudioService) -> None:
    """Register read/write MCP tools for manual selective Obsidian note sync.

    Args:
        mcp: MCPServer instance.
        active_service: Orchestrator service holding config paths.
    """

    @mcp.tool()
    def list_obsidian_sync_candidates(course_code: str = "") -> str:
        """List final `.md` notes under `03 Notes/` eligible for manual Obsidian sync.

        Args:
            course_code: Optional course filter.

        Returns:
            JSON string with `target_dir` and `items`.
        """
        items = list_sync_candidates(active_service.config.study_root_dir, course_code=course_code or None)
        target = (
            str(active_service.config.obsidian_sync_dir) if active_service.config.obsidian_sync_dir else ""
        )
        return json.dumps({"target_dir": target, "items": items}, ensure_ascii=False, indent=2)

    @mcp.tool()
    def sync_notes_to_obsidian(rel_paths: list[str], target_dir: str = "", confirm: bool = False) -> str:
        """Copy selected `.md` notes to the Obsidian / iCloud Vault folder (requires confirm=True).

        Args:
            rel_paths: Selected note paths relative to `study_root_dir`.
            target_dir: Optional override destination path (defaults to `OBSIDIAN_SYNC_DIR`).
            confirm: Must be True to copy files.

        Returns:
            JSON string with sync summary or `permission_denied` details.
        """
        if not confirm:
            return confirm_warning(
                f"Action not confirmed. Pass confirm=True to copy {len(rel_paths)} note(s) to Obsidian."
            )
        dest = (
            Path(target_dir.strip()).expanduser()
            if target_dir.strip()
            else active_service.config.obsidian_sync_dir
        )
        if dest is None:
            return json.dumps({"error": "OBSIDIAN_SYNC_DIR is not configured"}, ensure_ascii=False)
        res = sync_selected_notes(active_service.config.study_root_dir, dest, rel_paths)
        return json.dumps(res, ensure_ascii=False, indent=2)
