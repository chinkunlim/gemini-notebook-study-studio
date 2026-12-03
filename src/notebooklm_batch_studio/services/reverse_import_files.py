"""Import options and file helpers for bringing a remote Gemini Notebook in as a course (SPEC-030 R8)."""

from __future__ import annotations

import hashlib
import logging
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ReverseImportOptions:
    """Options controlling an optional reverse import from a remote Gemini Notebook.

    Attributes:
        notebook_id: Remote Gemini Notebook identifier.
        term: Required academic term matching `TERM_PATTERN` (e.g. `113-2`).
        course_no: Optional school course number (e.g. `CP90000`).
        course_code: Optional legacy/custom course code hint.
        course_name: Optional local course title (defaults to remote notebook title).
        language: Output language code for future local generations.
        record_only: True to import as `record-only` + `archived` without scheduling jobs.
        download_sources: Whether to download remote source fulltext locally as Markdown.
        download_artifacts: Whether to download remote artifacts locally.
        source_ids: Optional subset of remote source IDs to download (None = all).
        artifact_ids: Optional subset of remote artifact IDs to download (None = all).
    """

    notebook_id: str
    term: str = ""
    course_no: str = ""
    course_code: str | None = None
    course_name: str | None = None
    language: str = "zh-TW"
    record_only: bool = True
    download_sources: bool = True
    download_artifacts: bool = True
    source_ids: list[str] | None = None
    artifact_ids: list[str] | None = None


def _sanitize_filename(name: str, fallback: str) -> str:
    """Sanitize a remote title into a safe local filename stem.

    Args:
        name: Raw remote title.
        fallback: Fallback stem if sanitized result is empty.

    Returns:
        Safe filename stem without path separators.
    """
    cleaned = re.sub(r'[\\/:*?"<>|\r\n]+', "_", (name or "").strip()).strip(". ")
    return cleaned[:80] if cleaned else fallback


def derive_course_code(title: str, existing_codes: set[str]) -> str:
    """Derive a unique uppercase course code from a notebook title.

    Args:
        title: Remote notebook title.
        existing_codes: Set of course codes already in the local repository.

    Returns:
        Unique course code string.
    """
    ascii_tokens = re.findall(r"[A-Za-z0-9]+", title.upper())
    base = (
        "".join(ascii_tokens)[:12]
        or f"NB_{hashlib.sha1(title.encode('utf-8'), usedforsecurity=False).hexdigest()[:6].upper()}"
    )
    candidate = base
    idx = 2
    while candidate in existing_codes:
        candidate = f"{base}_{idx}"
        idx += 1
    return candidate


def write_source_markdown(
    dest_dir: Path, idx: int, source: dict[str, Any], fulltext: dict[str, Any]
) -> tuple[Path, str]:
    """Write a downloaded remote source fulltext to a local Markdown file.

    Args:
        dest_dir: Target local directory under DATA_DIR.
        idx: 1-based lecture sequence number.
        source: Normalized source metadata dictionary.
        fulltext: Fulltext payload returned by `get_source_fulltext`.

    Returns:
        Tuple of (written file Path, SHA-256 hex digest).
    """
    dest_dir.mkdir(parents=True, exist_ok=True)
    title = str(fulltext.get("title") or source.get("title") or f"source_{idx}")
    stem = _sanitize_filename(title, f"source_{idx:02d}")
    filename = f"{idx:02d}_{stem}.md" if not stem.lower().endswith(".md") else f"{idx:02d}_{stem}"
    target = dest_dir / filename
    body = str(fulltext.get("content") or "").strip()
    url = fulltext.get("url")
    header = f"# {title}\n\n" + (f"> Source URL: {url}\n\n" if url else "")
    content_text = header + (body if body else "_（遠端來源無純文字內容）_") + "\n"
    target.write_text(content_text, encoding="utf-8")
    digest = hashlib.sha256(content_text.encode("utf-8")).hexdigest()
    return target, digest
