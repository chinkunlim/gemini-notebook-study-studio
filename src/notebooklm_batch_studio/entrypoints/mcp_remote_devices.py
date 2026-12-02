"""MCP tools for remote device sessions (SPEC-033 R9)."""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from notebooklm_batch_studio.adapters.db.remote_device_repository import RemoteDeviceRepository
from notebooklm_batch_studio.entrypoints.mcp_confirm import confirm_warning
from notebooklm_batch_studio.services.remote_devices import RemoteDeviceService

if TYPE_CHECKING:
    from mcp.server.mcpserver import MCPServer

logger = logging.getLogger(__name__)


def register_remote_device_tools(mcp: MCPServer, session_factory: Callable[[], Any]) -> None:
    """Register `list_remote_devices` and `revoke_remote_device`.

    Args:
        mcp: MCPServer instance.
        session_factory: SQLAlchemy session factory.
    """
    service = RemoteDeviceService(RemoteDeviceRepository(session_factory))

    @mcp.tool(name="list_remote_devices")
    def list_remote_devices_tool() -> str:
        """List phones and tablets that signed in with the remote token.

        Returns:
            JSON with `devices` (id, label, created_at, last_seen_at, revoked) and `active`.
        """
        return json.dumps(service.list_devices(), ensure_ascii=False)

    @mcp.tool(name="revoke_remote_device")
    def revoke_remote_device_tool(device_id: str, confirm: bool = False) -> str:
        """Revoke one device so it must sign in with the token again.

        Args:
            device_id: Device id from `list_remote_devices`.
            confirm: Must be True to revoke.

        Returns:
            JSON confirmation payload or the result.
        """
        if not confirm:
            return confirm_warning("Pass confirm=True to revoke this device.", device_id=device_id)
        try:
            return json.dumps({"confirmed": True, **service.revoke(device_id)}, ensure_ascii=False)
        except ValueError as exc:
            return json.dumps({"confirmed": True, "error": str(exc)}, ensure_ascii=False)

    logger.debug("Registered remote device MCP tools")
