"""Smaller MCP tool sets for AI clients (SPEC-032 R20).

131 tools make AI clients choose worse. `notebooklm-batch-studio mcp --toolset study` (or
`MCP_TOOLSET=study`) keeps only learning queries and the everyday actions; `full` keeps everything.
"""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)

STUDY_TOOLS = frozenset(
    {
        # what to study and how it is going
        "list_courses",
        "get_course_status",
        "get_study_plan",
        "get_due_reviews",
        "get_insights",
        "get_focus_summary",
        "get_learning_record",
        "get_memory_strength",
        "get_weaknesses",
        "get_study_history",
        "get_cram_pack",
        # study material
        "get_quiz",
        "get_key_points",
        "get_saved_explanations",
        "list_course_notes",
        "get_artifact_files",
        # everyday actions
        "mark_study_step",
        "resolve_weakness_mistake",
        "ask_tutor",
        "explain_question",
        "save_qa_note",
        "start_queue",
        "pause_queue",
        "get_notebooklm_quota",
    }
)
TOOLSETS: dict[str, frozenset[str] | None] = {"full": None, "study": STUDY_TOOLS}


def apply_toolset(mcp: Any, name: str) -> list[str]:
    """Remove every tool not in the chosen set.

    Args:
        mcp: MCPServer with all tools registered.
        name: "full" or "study".

    Returns:
        Names of the tools kept, sorted.

    Raises:
        ValueError: For an unknown tool set name.
    """
    if name not in TOOLSETS:
        raise ValueError(f"沒有這個工具組：{name}（可用：{'、'.join(TOOLSETS)}）")
    keep = TOOLSETS[name]
    registered = [t.name for t in mcp._tool_manager.list_tools()]
    if keep is not None:
        for tool in registered:
            if tool not in keep:
                mcp.remove_tool(tool)
    kept = sorted(t.name for t in mcp._tool_manager.list_tools())
    logger.info("MCP tool set %s: %d tools", name, len(kept))
    return kept
