"""Turn notebooklm-py artifacts into plain rows and pick the downloader for an artifact kind."""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)


_DOWNLOAD_METHOD_RULES: tuple[tuple[tuple[str, ...], str], ...] = (
    (("quiz", "exam"), "download_quiz"),
    (("flashcard",), "download_flashcards"),
    (("audio",), "download_audio"),
    (("report", "briefing", "study_guide"), "download_report"),
    (("slide",), "download_slide_deck"),
    (("infographic",), "download_infographic"),
    (("mind_map", "mindmap"), "download_mind_map"),
    (("data_table", "table"), "download_data_table"),
    (("video",), "download_video"),
)


def serialize_artifact(artifact: Any) -> dict[str, Any]:
    """Convert one remote notebooklm-py artifact object into a summary dict.

    Args:
        artifact: Remote artifact descriptor returned by `client.artifacts.list`.

    Returns:
        Normalized metadata dictionary.
    """
    kind_str = artifact.kind.value if hasattr(artifact.kind, "value") else str(artifact.kind)
    return {
        "id": str(artifact.id),
        "title": getattr(artifact, "title", None) or "Untitled",
        "kind": kind_str.lower(),
        "status": getattr(artifact, "status_str", "done"),
        "is_completed": getattr(artifact, "is_completed", True),
        "created_at": str(getattr(artifact, "created_at", "")),
    }


def downloader_name_for_kind(kind: str) -> str:
    """Resolve the `client.artifacts.download_*` method name for an artifact kind string.

    Args:
        kind: Artifact type or label string.

    Returns:
        Attribute name on `client.artifacts`.
    """
    k = kind.lower()
    for needles, method_name in _DOWNLOAD_METHOD_RULES:
        if any(needle in k for needle in needles):
            return method_name
    return "download_report"
