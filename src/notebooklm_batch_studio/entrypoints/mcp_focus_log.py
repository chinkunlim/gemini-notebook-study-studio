"""MCP tools for focus rounds finished on the ESP32 Companion (SPEC-044 R4)."""

from __future__ import annotations

import json
import logging
import uuid
from typing import TYPE_CHECKING, Any

from notebooklm_batch_studio.adapters.db.focus_repository import FocusRepository
from notebooklm_batch_studio.entrypoints.mcp_confirm import confirm_warning
from notebooklm_batch_studio.services import focus_log

if TYPE_CHECKING:
    from mcp.server.mcpserver import MCPServer

logger = logging.getLogger(__name__)


def register_focus_log_tools(mcp: MCPServer, session_factory: Any) -> None:
    """Register get_focus_summary (read-only) and record_focus_session (needs confirm).

    Args:
        mcp: MCPServer instance.
        session_factory: SQLAlchemy sessionmaker.
    """

    @mcp.tool(name="get_focus_summary")
    def get_focus_summary_tool() -> str:
        """Focus minutes and rounds finished on the ESP32 Companion today and over the last 7 days.

        Returns:
            JSON summary with today, week and minutes per day.
        """
        with session_factory() as db:
            return json.dumps(focus_log.summary_payload(FocusRepository(db)), ensure_ascii=False)

    @mcp.tool(name="record_focus_session")
    def record_focus_session_tool(
        minutes: int, key: str | None = None, course_code: str | None = None, confirm: bool = False
    ) -> str:
        """Store one finished focus round (source esp32). Needs confirm=True.

        Args:
            minutes: Length of the round, 1–180.
            key: De-duplication key; a new one is made when omitted.
            course_code: Active course code, if known.
            confirm: Must be True to write.

        Returns:
            JSON `{"recorded": bool}`, or a confirmation warning.
        """
        if not confirm:
            return confirm_warning(f"將新增一筆 {minutes} 分鐘的專注紀錄；請以 confirm=True 再呼叫。")
        body = {
            "key": key or uuid.uuid4().hex,
            "source": "esp32",
            "minutes": minutes,
            "course_code": course_code,
        }
        with session_factory() as db:
            return json.dumps(focus_log.record_session(FocusRepository(db), body))
