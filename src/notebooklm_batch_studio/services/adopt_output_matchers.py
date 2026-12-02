"""Match existing NotebookLM output files to artifact types and versions (used by adopt_outputs, SPEC-015,
SPEC-030 R8).
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from pathlib import Path

from notebooklm_batch_studio.domain.models import ArtifactType
from notebooklm_batch_studio.services.artifact_runner import (
    MIND_MAP_TYPES,
    REPORT_FORMATS,
    SIMPLE_OUTPUTS,
)
from notebooklm_batch_studio.services.converters.image_fitter import DEVICE_TARGETS
from notebooklm_batch_studio.services.quiz_runner import MOCK_EXAM_TYPES, QUIZ_TYPES

logger = logging.getLogger(__name__)


# `_vN` inserted by `domain.naming.versioned_name` before the extension or the next `_` (Refs: SPEC-017)
_RE_VERSION = re.compile(r"_v(\d+)(?=[._])")


@dataclass(frozen=True)
class MatchedArtifact:
    """Internal representation of one matched local artifact deliverable."""

    artifact_type: ArtifactType
    output_file: Path
    interactive_path: Path | None = None
    version: int = 1


def match_audio(files: dict[str, Path], claimed: set[str], lecture_no: int | None) -> MatchedArtifact | None:
    """Match an audio overview `.m4a` file for lecture or course-synthesis scope.

    Args:
        files: Directory filename-to-path map.
        claimed: Mutable set of claimed filenames in this folder.
        lecture_no: Sequence number or None for `_course_synthesis`.

    Returns:
        `MatchedArtifact` when matched, otherwise None.
    """
    if lecture_no is None:
        match = next((n for n in files if n not in claimed and n.endswith("_course_audio.m4a")), None)
        if match is None:
            return None
        claimed.add(match)
        return MatchedArtifact(ArtifactType.COURSE_AUDIO, files[match])

    suffixes = (f"_L{lecture_no:02d}_audio.m4a", f"_L{lecture_no}_audio.m4a")
    match = next(
        (n for n in files if n not in claimed and any(n.endswith(suf) for suf in suffixes)),
        None,
    )
    if match is None:
        match = next(
            (n for n in files if n not in claimed and n.endswith("_audio.m4a") and "_course_audio" not in n),
            None,
        )
    if match is None:
        return None
    claimed.add(match)
    return MatchedArtifact(ArtifactType.AUDIO, files[match])


def match_quizzes(files: dict[str, Path], claimed: set[str], is_course: bool) -> list[MatchedArtifact]:
    """Match quiz or mock-exam artifact groups using `QUIZ_TYPES` / `MOCK_EXAM_TYPES`.

    Args:
        files: Directory filename-to-path map.
        claimed: Mutable set of claimed filenames in this folder.
        is_course: True when scanning `_course_synthesis`.

    Returns:
        List of matched quiz/mock-exam `MatchedArtifact` entries.
    """
    matched: list[MatchedArtifact] = []
    types = MOCK_EXAM_TYPES if is_course else QUIZ_TYPES
    for art_type in types:
        prefix = f"{art_type.value}_"
        companions = (
            f"{prefix}quiz.json",
            f"{prefix}interactive_quiz.html",
            f"{prefix}題目卷.md",
            f"{prefix}答案卷.md",
            f"{prefix}題目卷.pdf",
            f"{prefix}答案卷.pdf",
        )
        primary_name = f"{prefix}quiz.json" if f"{prefix}quiz.json" in files else f"{prefix}題目卷.md"
        if primary_name not in files:
            continue
        claimed.update(name for name in companions if name in files)
        inter_path = files.get(f"{prefix}interactive_quiz.html")
        matched.append(MatchedArtifact(art_type, files[primary_name], inter_path))
    if matched:
        claimed.update(compat for compat in ("quiz.json", "答案卷.md") if compat in files)
    return matched


def match_flashcards_and_mindmap(
    files: dict[str, Path], claimed: set[str], is_course: bool
) -> list[MatchedArtifact]:
    """Match flashcards and mind-map deliverable groups reusing `MIND_MAP_TYPES`.

    Args:
        files: Directory filename-to-path map.
        claimed: Mutable set of claimed filenames in this folder.
        is_course: True when scanning `_course_synthesis`.

    Returns:
        List of matched `MatchedArtifact` entries.
    """
    matched: list[MatchedArtifact] = []
    if not is_course and ("anki.csv" in files or "flashcards.json" in files):
        primary = files["anki.csv"] if "anki.csv" in files else files["flashcards.json"]
        claimed.update(name for name in ("anki.csv", "flashcards.json") if name in files)
        matched.append(MatchedArtifact(ArtifactType.FLASHCARDS, primary))

    mm_candidates = ("mindmap.opml", "mindmap.json", "mindmap.md")
    present_mm = [name for name in mm_candidates if name in files]
    if present_mm:
        mm_type = MIND_MAP_TYPES[1] if is_course else MIND_MAP_TYPES[0]
        claimed.update(present_mm)
        matched.append(MatchedArtifact(mm_type, files[present_mm[0]]))
    return matched


def match_reports(files: dict[str, Path], claimed: set[str], lecture_no: int | None) -> list[MatchedArtifact]:
    """Match generated report `.md` files and companion HTML using `REPORT_FORMATS`.

    Args:
        files: Directory filename-to-path map.
        claimed: Mutable set of claimed filenames in this folder.
        lecture_no: Sequence number or None for `_course_synthesis`.

    Returns:
        List of matched report `MatchedArtifact` entries.
    """
    is_course = lecture_no is None
    matched: list[MatchedArtifact] = []
    for art_type, fmt in REPORT_FORMATS.items():
        if art_type.value.startswith("course_") != is_course:
            continue
        suffixes = (
            (f"_Course_{fmt}.md",)
            if is_course
            else (f"_L{lecture_no}_{fmt}.md", f"_L{lecture_no:02d}_{fmt}.md")
        )
        name = next(
            (n for n in files if n not in claimed and any(n.endswith(suf) for suf in suffixes)),
            None,
        )
        if name is None:
            continue
        claimed.add(name)
        inter_name = f"{Path(name).stem}_interactive.html"
        inter_path = files.get(inter_name)
        if inter_path is not None:
            claimed.add(inter_name)
        matched.append(MatchedArtifact(art_type, files[name], inter_path))
    return matched


def _claim_infographic_devices(files: dict[str, Path], claimed: set[str], stem: str) -> None:
    """Claim device-fitted infographic exports named via `DEVICE_TARGETS`.

    Args:
        files: Directory filename-to-path map.
        claimed: Mutable set of claimed filenames in this folder.
        stem: Base infographic stem (e.g. `infographic`).
    """
    for target in DEVICE_TARGETS:
        dev_name = f"{stem}_{target.suffix}{target.extension}"
        if dev_name in files:
            claimed.add(dev_name)


def match_simple_outputs(files: dict[str, Path], claimed: set[str], is_course: bool) -> list[MatchedArtifact]:
    """Match single-shot artifacts using `SIMPLE_OUTPUTS` and `DEVICE_TARGETS`.

    Args:
        files: Directory filename-to-path map.
        claimed: Mutable set of claimed filenames in this folder.
        is_course: True when scanning `_course_synthesis`.

    Returns:
        List of matched simple-output `MatchedArtifact` entries.
    """
    matched: list[MatchedArtifact] = []
    for art_type, (kind, lecture_name, course_name) in SIMPLE_OUTPUTS.items():
        if art_type.value.startswith("course_") != is_course:
            continue
        base_name = course_name if is_course else lecture_name
        candidates = [base_name]
        if kind == "slide_deck":
            candidates.append(base_name.removesuffix(".pdf") + ".pptx")
        hit = next((cand for cand in candidates if cand in files and cand not in claimed), None)
        if hit is None:
            continue
        claimed.add(hit)
        if kind == "infographic":
            _claim_infographic_devices(files, claimed, Path(hit).stem)
        matched.append(MatchedArtifact(art_type, files[hit]))
    return matched


def split_version(name: str) -> tuple[int, str]:
    """Split a regenerated file name into `(version, base_name)`.

    Args:
        name: File name such as `infographic_v2.png` or `quiz_1_v2_quiz.json`.

    Returns:
        `(N, name without _vN)` for N >= 2, else `(1, name)`.
    """
    match = _RE_VERSION.search(name)
    if match is None or int(match.group(1)) < 2:
        return 1, name
    return int(match.group(1)), name[: match.start()] + name[match.end() :]
