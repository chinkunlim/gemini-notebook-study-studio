"""Course lifecycle service: archive, restore, and transactional safe course-code rename (Refs: SPEC-014)."""

from __future__ import annotations

import dataclasses
import logging
from collections.abc import Callable
from pathlib import Path
from typing import Any, Protocol

from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.domain.exceptions import NotFoundError
from notebooklm_batch_studio.domain.models import Course, CourseStatus
from notebooklm_batch_studio.domain.path_safety import validate_path_segment
from notebooklm_batch_studio.domain.repositories import CourseRepositoryProtocol, QueueRepositoryProtocol
from notebooklm_batch_studio.domain.study_layout import CategoryRole
from notebooklm_batch_studio.services.course_code_file_sync import (
    has_qa_frontmatter_code,
    rollback_files,
    sync_all_files,
)
from notebooklm_batch_studio.services.course_rename_files import (
    build_path_rewrites,
    build_rename_target_bundle,
    check_active_locks,
    collect_legacy_and_review_pairs,
    collect_state_pairs,
)

logger = logging.getLogger(__name__)


class CourseIdentityRepositoryProtocol(Protocol):
    """Transactional DB identity repository contract for safe course-code renames."""

    def preview_rename(self, old_code: str, new_code: str) -> dict[str, int]:
        """Count affected rows for a proposed rename.

        Args:
            old_code: Current course code.
            new_code: Proposed replacement course code.

        Returns:
            Table-name to affected row-count mapping.
        """
        ...

    def rename_code(
        self,
        old_code: str,
        new_code: str,
        *,
        commit: bool = True,
        path_rewrites: list[tuple[str, str]] | None = None,
    ) -> dict[str, int]:
        """Apply rename inside the DB session.

        Args:
            old_code: Current course code.
            new_code: Proposed replacement course code.
            commit: Whether to commit immediately.
            path_rewrites: Optional `(old_prefix, new_prefix)` pairs to rewrite `artifact_jobs.output_file`.

        Returns:
            Table-name to affected row-count mapping.
        """
        ...

    def commit(self) -> None:
        """Commit the active DB transaction."""
        ...

    def rollback(self) -> None:
        """Roll back the active DB transaction."""
        ...


class CourseLifecycleService:
    """Orchestrates course archival, restoration, and atomic course-code renaming."""

    def __init__(
        self,
        course_repo: CourseRepositoryProtocol,
        queue_repo: QueueRepositoryProtocol,
        identity_repo: CourseIdentityRepositoryProtocol,
        config: AppConfig,
    ) -> None:
        """Bind repositories and application config.

        Args:
            course_repo: Course repository.
            queue_repo: Queue repository.
            identity_repo: Transactional course identity repository.
            config: Application configuration.
        """
        self.course_repo = course_repo
        self.queue_repo = queue_repo
        self.identity_repo = identity_repo
        self.config = config

    def _require_course(self, code: str) -> Course:
        """Load a course or raise ValueError if absent.

        Args:
            code: Course code.

        Returns:
            Loaded `Course` domain model.
        """
        course = self.course_repo.get_course(code)
        if course is None:
            raise NotFoundError(f"找不到課程：{code}")
        return course

    def _set_status(self, code: str, status: CourseStatus) -> dict[str, Any]:
        """Persist a new lifecycle `status` for `code`.

        Args:
            code: Course code.
            status: Target `CourseStatus`.

        Returns:
            Status summary dictionary with `code` and `status`.
        """
        course = self._require_course(code)
        updated = dataclasses.replace(course, status=status)
        self.course_repo.save_course(updated)
        logger.info("Updated course %s status to %s", code, status.value)
        return {"code": code, "status": status.value}

    def archive(self, code: str) -> dict[str, Any]:
        """Archive an active course so it leaves the queue, Today view, and due reviews.

        Args:
            code: Course code.

        Returns:
            Status summary dictionary with `code` and `status`.
        """
        return self._set_status(code, CourseStatus.ARCHIVED)

    def restore(self, code: str) -> dict[str, Any]:
        """Restore an archived course back to active study and queue eligibility.

        Args:
            code: Course code.

        Returns:
            Status summary dictionary with `code` and `status`.
        """
        return self._set_status(code, CourseStatus.ACTIVE)

    def _collect_file_targets(self, course: Course, old_code: str, new_code: str) -> dict[str, Any]:
        """Discover all local files that must stay in sync when renaming `old_code` -> `new_code`.

        Args:
            course: Loaded `Course` object.
            old_code: Current course code.
            new_code: Replacement course code.

        Returns:
            Dictionary describing `toml`, `state_files`, `scratch_src`, `scratch_dst`, `qa_files`, and counts.
        """
        study_root = Path(course.study_dir) if course.study_dir else None
        toml_path = (
            study_root / "course.toml" if study_root and (study_root / "course.toml").is_file() else None
        )
        state_files = collect_state_pairs(self.config.notes_state_dir, old_code, new_code)
        scratch_root = self.config.scratch_kind_dir("notes")
        scratch_src = scratch_root / old_code if (scratch_root / old_code).is_dir() else None
        output_pairs, review_pairs = collect_legacy_and_review_pairs(self.config, course, old_code, new_code)
        qa_files = self._collect_qa_files(study_root, scratch_src, old_code)
        return build_rename_target_bundle(
            {
                "toml": toml_path,
                "state_files": state_files,
                "scratch_src": scratch_src,
                "scratch_dst": scratch_root / new_code,
                "output_pairs": output_pairs,
                "review_pairs": review_pairs,
                "qa_files": qa_files,
            }
        )

    def _collect_qa_files(
        self, study_root: Path | None, scratch_src: Path | None, old_code: str
    ) -> list[Path]:
        """Collect QA Markdown files under study notes folders or scratch notes referencing `old_code`.

        Args:
            study_root: Course study directory if configured.
            scratch_src: Course scratch notes folder if present.
            old_code: Current course code.

        Returns:
            Ordered list of matching Markdown paths.
        """
        candidates: list[Path] = []
        if study_root is not None and study_root.is_dir():
            for notes_dir in self.config.study_layout.category_dirs(study_root, CategoryRole.NOTES):
                qa_dir = notes_dir / "QA_Notes"
                if qa_dir.is_dir():
                    candidates.extend(sorted(qa_dir.glob("*.md")))
        if scratch_src is not None and scratch_src.is_dir():
            candidates.extend(sorted(scratch_src.glob("*.md")))
        return [p for p in candidates if has_qa_frontmatter_code(p, old_code)]

    def rename(self, old_code: str, new_code: str, *, dry_run: bool = True) -> dict[str, Any]:
        """Preview or transactionally execute a safe course-code rename without moving study folders.

        Args:
            old_code: Current course code.
            new_code: Replacement course code.
            dry_run: When True (default), compute counts without modifying DB or files.

        Returns:
            Result dictionary containing `dry_run`, `old_code`, `new_code`, `tables`, and `files`.
        """
        validate_path_segment(new_code, "course_code")
        table_counts = self.identity_repo.preview_rename(old_code, new_code)
        check_active_locks(self.config, old_code, table_counts.get("literature_items", 0))
        course = self._require_course(old_code)
        targets = self._collect_file_targets(course, old_code, new_code)
        if dry_run:
            return {
                "dry_run": True,
                "old_code": old_code,
                "new_code": new_code,
                "tables": table_counts,
                "files": targets["counts"],
            }
        return self._apply_rename(old_code, new_code, targets)

    def _apply_rename(self, old_code: str, new_code: str, targets: dict[str, Any]) -> dict[str, Any]:
        """Apply DB and local-file updates inside a single rollback-safe unit of work.

        Args:
            old_code: Current course code.
            new_code: Replacement course code.
            targets: Collected filesystem target paths from `_collect_file_targets`.

        Returns:
            Result dictionary with applied counts.
        """
        undo: list[Callable[[], None]] = []
        path_rewrites = build_path_rewrites(targets)
        try:
            table_counts = self.identity_repo.rename_code(
                old_code, new_code, commit=False, path_rewrites=path_rewrites
            )
            file_counts = sync_all_files(targets, old_code, new_code, undo)
            self.identity_repo.commit()
        except Exception:
            rollback_files(undo)
            self.identity_repo.rollback()
            raise
        logger.info("Applied course rename %s -> %s", old_code, new_code)
        return {
            "dry_run": False,
            "old_code": old_code,
            "new_code": new_code,
            "tables": table_counts,
            "files": file_counts,
        }
