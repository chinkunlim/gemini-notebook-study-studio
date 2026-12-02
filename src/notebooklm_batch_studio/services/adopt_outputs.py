"""Adopt pre-existing local NotebookLM outputs into done artifact_jobs (Refs: SPEC-015)."""

from __future__ import annotations

import logging
import re
import uuid
from dataclasses import replace
from pathlib import Path
from typing import Any

from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.domain.exceptions import CourseNotFoundError
from notebooklm_batch_studio.domain.models import ArtifactJob, ArtifactType, JobStatus
from notebooklm_batch_studio.domain.naming import label_for
from notebooklm_batch_studio.domain.repositories import CourseRepositoryProtocol, QueueRepositoryProtocol
from notebooklm_batch_studio.domain.study_hierarchy import resolve_course_output_root
from notebooklm_batch_studio.services.adopt_output_matchers import (
    MatchedArtifact,
    match_audio,
    match_flashcards_and_mindmap,
    match_quizzes,
    match_reports,
    match_simple_outputs,
    split_version,
)

logger = logging.getLogger(__name__)

_RE_LECTURE_DIR = re.compile(r"^(\d+)_")


def _collect_target_dirs(output_root: Path) -> list[tuple[int | None, Path]]:
    """Collect sorted lecture folders (`NN_*`) and `_course_synthesis` under `output_root`.

    Args:
        output_root: Resolved course NotebookLM output root directory.

    Returns:
        List of `(lecture_no_or_none, folder_path)` sorted by lecture number then synthesis.
    """
    if not output_root.is_dir():
        return []
    targets: list[tuple[int | None, Path]] = []
    for entry in output_root.iterdir():
        if entry.is_symlink() or not entry.is_dir() or entry.name.startswith("."):
            continue
        if entry.name == "_course_synthesis":
            targets.append((None, entry))
            continue
        match = _RE_LECTURE_DIR.match(entry.name)
        if match:
            targets.append((int(match.group(1)), entry))
    return sorted(targets, key=lambda item: (item[0] is None, item[0] or 0, item[1].name))


def _list_visible_files(folder: Path) -> dict[str, Path]:
    """Return sorted visible non-symlink filename-to-Path map inside `folder`.

    Args:
        folder: Directory containing generated artifact files.

    Returns:
        Dictionary mapping filenames to `Path` objects.
    """
    return {
        p.name: p
        for p in sorted(folder.iterdir(), key=lambda p: p.name)
        if p.is_file() and not p.is_symlink() and not p.name.startswith(".")
    }


def _scan_folder_artifacts(folder: Path, lecture_no: int | None) -> tuple[list[MatchedArtifact], list[str]]:
    """Match deliverables of every version in one folder and collect unmapped filenames.

    Args:
        folder: Directory path (`<NN>_<slug>` or `_course_synthesis`).
        lecture_no: Integer lecture number, or None for `_course_synthesis`.

    Returns:
        Tuple of `(matched_artifacts, unmapped_filenames)`.
    """
    groups: dict[int, dict[str, Path]] = {}
    for name, path in _list_visible_files(folder).items():
        version, base = split_version(name)
        groups.setdefault(version, {})[base] = path
    matched: list[MatchedArtifact] = []
    unmapped: list[str] = []
    for version in sorted(groups):
        found, rest = _match_file_group(groups[version], lecture_no)
        matched.extend(replace(item, version=version) for item in found)
        unmapped.extend(groups[version][base].name for base in rest)
    return matched, unmapped


def _match_file_group(
    files: dict[str, Path], lecture_no: int | None
) -> tuple[list[MatchedArtifact], list[str]]:
    """Match one version group (names already stripped of `_vN`) against the naming rules.

    Args:
        files: Base-name-to-path map for one version.
        lecture_no: Integer lecture number, or None for `_course_synthesis`.

    Returns:
        Tuple of `(matched_artifacts, unmapped_base_names)`.
    """
    claimed: set[str] = set()
    is_course = lecture_no is None
    matched: list[MatchedArtifact] = []

    audio = match_audio(files, claimed, lecture_no)
    if audio is not None:
        matched.append(audio)
    matched.extend(match_quizzes(files, claimed, is_course))
    matched.extend(match_flashcards_and_mindmap(files, claimed, is_course))
    matched.extend(match_reports(files, claimed, lecture_no))
    matched.extend(match_simple_outputs(files, claimed, is_course))
    matched.sort(key=lambda item: item.artifact_type.value)

    return matched, [name for name in files if name not in claimed]


def _make_adopted_job(course_code: str, lecture_no: int | None, item: MatchedArtifact) -> ArtifactJob:
    """Construct a DONE `ArtifactJob` representing an existing local file.

    Args:
        course_code: Registered course identifier.
        lecture_no: Lecture sequence number or None for course synthesis.
        item: Matched local deliverable metadata.

    Returns:
        Unsaved `ArtifactJob` ready to persist via `QueueRepository`.
    """
    return ArtifactJob(
        id=str(uuid.uuid4()),
        course_code=course_code,
        lecture_no=lecture_no,
        artifact_type=item.artifact_type,
        status=JobStatus.DONE,
        version=item.version,
        output_file=str(item.output_file),
        interactive_path=str(item.interactive_path) if item.interactive_path else None,
        source_origin="adopted",
    )


def _match_row_dict(item: MatchedArtifact, *, is_skip: bool) -> dict[str, Any]:
    """Serialize one matched deliverable row for dry-run and apply responses.

    Args:
        item: Matched local deliverable metadata.
        is_skip: True when a matching job already exists in DB.

    Returns:
        Dictionary describing the matched deliverable and planned status.
    """
    return {
        "artifact_type": item.artifact_type.value,
        "label": label_for(item.artifact_type),
        "output_file": str(item.output_file),
        "interactive_path": str(item.interactive_path) if item.interactive_path else None,
        "status": "skip" if is_skip else "create",
        "version": item.version,
    }


def _build_folder_plan(
    course_code: str,
    folder: Path,
    lecture_no: int | None,
    existing_keys: set[tuple[int | None, ArtifactType, int]],
) -> tuple[dict[str, Any], list[ArtifactJob], int]:
    """Scan one output directory and assemble preview rows and new `ArtifactJob` objects.

    Args:
        course_code: Target course identifier.
        folder: Subdirectory (`<NN>_<slug>` or `_course_synthesis`).
        lecture_no: Lecture sequence number or None for course synthesis.
        existing_keys: Existing `(lecture_no, artifact_type, version)` triples in DB.

    Returns:
        Tuple of `(lecture_entry_dict, pending_new_jobs, skip_count)`.
    """
    matched, unmapped = _scan_folder_artifacts(folder, lecture_no)
    new_jobs: list[ArtifactJob] = []
    rows: list[dict[str, Any]] = []
    skip_count = 0
    for item in matched:
        is_skip = (lecture_no, item.artifact_type, item.version) in existing_keys
        skip_count += int(is_skip)
        if not is_skip:
            new_jobs.append(_make_adopted_job(course_code, lecture_no, item))
        rows.append(_match_row_dict(item, is_skip=is_skip))
    entry = {"lecture_no": lecture_no, "folder": folder.name, "matched": rows, "unmapped_files": unmapped}
    return entry, new_jobs, skip_count


class AdoptOutputsService:
    """Service scanning local NotebookLM output folders to adopt done jobs without API calls."""

    def __init__(
        self,
        config: AppConfig,
        course_repo: CourseRepositoryProtocol,
        queue_repo: QueueRepositoryProtocol,
    ) -> None:
        """Bind configuration and persistence repositories.

        Args:
            config: Loaded application configuration.
            course_repo: Course metadata repository.
            queue_repo: Artifact job queue repository.
        """
        self.config = config
        self.course_repo = course_repo
        self.queue_repo = queue_repo

    def _collect_plan(
        self, course_code: str, output_root: Path
    ) -> tuple[list[dict[str, Any]], list[ArtifactJob], list[str], int]:
        """Scan all target folders under `output_root` and aggregate plan rows.

        Args:
            course_code: Registered course identifier.
            output_root: Course NotebookLM output root directory.

        Returns:
            Tuple of `(lecture_entries, new_jobs, all_unmapped, skip_count)`.
        """
        existing_keys = {
            (j.lecture_no, j.artifact_type, j.version)
            for j in self.queue_repo.list_jobs(course_code=course_code)
        }
        lectures_out: list[dict[str, Any]] = []
        all_unmapped: list[str] = []
        new_jobs: list[ArtifactJob] = []
        would_skip = 0
        for lecture_no, folder in _collect_target_dirs(output_root):
            entry, jobs, skips = _build_folder_plan(course_code, folder, lecture_no, existing_keys)
            lectures_out.append(entry)
            new_jobs.extend(jobs)
            would_skip += skips
            all_unmapped.extend(f"{folder.name}/{name}" for name in entry["unmapped_files"])
        return lectures_out, new_jobs, all_unmapped, would_skip

    def adopt_existing_outputs(self, code: str, dry_run: bool = True) -> dict[str, Any]:
        """Adopt existing local NotebookLM deliverables into done `artifact_jobs` rows.

        Args:
            code: Registered course identifier.
            dry_run: Preview matched/unmapped counts without writing DB when True.

        Returns:
            Summary payload with per-folder matches, `unmapped_files`, and job counters.

        Raises:
            CourseNotFoundError: When `code` is not registered.
        """
        course = self.course_repo.get_course(code)
        if course is None:
            raise CourseNotFoundError(f"Course not found: {code}")

        output_root = resolve_course_output_root(
            self.config.courses_output_dir, course.code, course.study_dir
        )
        lectures_out, new_jobs, all_unmapped, would_skip = self._collect_plan(course.code, output_root)
        created = self.queue_repo.enqueue_jobs(new_jobs) if (not dry_run and new_jobs) else 0
        logger.info(
            "Adopt outputs course=%s dry_run=%s create=%d skip=%d",
            course.code,
            dry_run,
            len(new_jobs),
            would_skip,
        )
        return {
            "course_code": course.code,
            "dry_run": dry_run,
            "output_root": str(output_root),
            "lectures": lectures_out,
            "unmapped_files": all_unmapped,
            "would_create": len(new_jobs),
            "would_skip": would_skip,
            "created": created,
            "skipped": would_skip if not dry_run else 0,
        }
