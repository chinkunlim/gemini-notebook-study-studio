"""Course onboarding & query helpers extracted from the batch orchestrator."""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import Any

from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.domain.exceptions import CourseNotFoundError, SourceLimitExceededError
from notebooklm_batch_studio.domain.models import Course, Lecture, ProfileName
from notebooklm_batch_studio.domain.repositories import (
    CourseRepositoryProtocol,
    NotebookLMClientProtocol,
    QueueRepositoryProtocol,
)
from notebooklm_batch_studio.domain.study_hierarchy import (
    resolve_lecture_pdf_path,
)
from notebooklm_batch_studio.services.course_parser import keep_lecture_source, scan_course_directory
from notebooklm_batch_studio.services.course_placement import (
    prepare_course_for_registration,
    upload_material_sources,
)
from notebooklm_batch_studio.services.course_settings import CourseSettingsService
from notebooklm_batch_studio.services.job_planner import list_material_source_pdfs
from notebooklm_batch_studio.services.job_views import (
    preview_job_types,
)
from notebooklm_batch_studio.services.quota_planner import estimate_quota_plan, read_quota_or_none
from notebooklm_batch_studio.services.textbook_split import (
    auto_split_unsplit_textbooks,
    preview_unsplit_textbook_chapters,
)
from notebooklm_batch_studio.services.textbook_split_io import TextbookPdfProtocol

logger = logging.getLogger(__name__)


class CourseOnboarding:
    """Folder registration, notebook source setup, and batch folder previews."""

    def __init__(
        self,
        course_repo: CourseRepositoryProtocol,
        queue_repo: QueueRepositoryProtocol,
        notebooklm_client: NotebookLMClientProtocol,
        config: AppConfig,
        course_settings: CourseSettingsService,
        enqueue_fn: Callable[[str], int],
    ) -> None:
        """Initialize course onboarding helper.

        Args:
            course_repo: Course repository.
            queue_repo: Queue repository.
            notebooklm_client: Gemini Notebook client protocol.
            config: Application configuration.
            course_settings: Course settings service.
            enqueue_fn: Callback enqueueing artifact jobs for a course code.
        """
        self.course_repo = course_repo
        self.queue_repo = queue_repo
        self.notebooklm_client = notebooklm_client
        self.config = config
        self.course_settings = course_settings
        self.enqueue_course_artifacts = enqueue_fn

    def register_course_folder(self, folder_path: Path | str) -> Course:
        """Scan a folder, detect course code and lectures, and persist to database.

        Args:
            folder_path: Filesystem path to course directory containing PDFs.

        Returns:
            The saved domain Course entity.
        """
        path = Path(folder_path)
        scanned = scan_course_directory(path, layout=self.config.study_layout)
        course = keep_lecture_source(
            scanned, self.course_repo.get_course(scanned.code), self.config.study_layout
        )
        self.course_repo.save_course(course)
        logger.info("Registered course %s with %d lectures", course.code, len(course.lectures))
        return course

    async def _ensure_notebook_id(self, course: Course) -> tuple[str, dict[str, str]]:
        """Resolve or create the Gemini Notebook notebook ID for a course.

        Args:
            course: Course entity.

        Returns:
            Tuple of (notebook_id, existing_sources_mapping).
        """
        existing_sources: dict[str, str] = {}
        if course.notebook_id:
            return course.notebook_id, existing_sources

        # Clean title format: avoid repeating name if code equals or contains name. Refs: ISSUE-037
        title = (
            course.name
            if course.code == course.name or course.code in course.name
            else f"[{course.code}] {course.name}"
        )
        found = await self.notebooklm_client.find_notebook_by_title(title) if course.reuse_notebook else None
        if found:
            notebook_id = found
            existing_sources = await self.notebooklm_client.list_ready_sources(found)
            logger.info("Reusing Gemini Notebook notebook %s for %s", found, course.code)
        else:
            notebook_id = await self.notebooklm_client.create_notebook(title)
            logger.info("Created Gemini Notebook notebook %s for %s", notebook_id, course.code)

        self.course_repo.update_notebook_id(course.code, notebook_id)
        return notebook_id, existing_sources

    async def _perform_lecture_upload(
        self, course_code: str, notebook_id: str, lec: Lecture, pdf_file: Path
    ) -> None:
        """Upload one local PDF file and wait for Gemini Notebook source parsing.

        Args:
            course_code: Course identifier.
            notebook_id: Target Gemini Notebook notebook ID.
            lec: Lecture metadata object.
            pdf_file: Resolved path to the lecture PDF file.
        """
        try:
            self.course_repo.update_lecture_upload_status(course_code, lec.no, "uploading")
            source_id = await self.notebooklm_client.upload_source(notebook_id, str(pdf_file))
            self.course_repo.update_lecture_upload_status(course_code, lec.no, "parsing", source_id=source_id)
            await self.notebooklm_client.wait_source_ready(notebook_id, source_id)
            self.course_repo.update_lecture_upload_status(course_code, lec.no, "ready", source_id=source_id)
            logger.info("Uploaded lecture %d (%s) -> source %s (ready)", lec.no, lec.filename, source_id)
        except Exception as upload_err:
            self.course_repo.update_lecture_upload_status(
                course_code, lec.no, "failed", error_message=str(upload_err)
            )
            logger.exception("Failed to upload lecture %d (%s): %s", lec.no, lec.filename, upload_err)
            raise

    async def _upload_single_lecture(
        self,
        course: Course,
        notebook_id: str,
        lec: Lecture,
        existing_sources: dict[str, str],
    ) -> None:
        """Upload a single lecture PDF to Gemini Notebook or reuse existing source.

        Args:
            course: Associated domain Course entity.
            notebook_id: Target Gemini Notebook notebook ID.
            lec: Lecture metadata object.
            existing_sources: Map of existing filename to source ID.
        """
        if (not lec.source_id or lec.upload_status == "failed") and lec.filename in existing_sources:
            src_id = existing_sources[lec.filename]
            self.course_repo.update_lecture_upload_status(course.code, lec.no, "ready", source_id=src_id)
            logger.info("Lecture %d reuses existing source %s", lec.no, src_id)
            return

        if lec.source_id and lec.upload_status != "failed":
            self.course_repo.update_lecture_upload_status(
                course.code, lec.no, "ready", source_id=lec.source_id
            )
            return

        pdf_file = resolve_lecture_pdf_path(course.source_dir, lec.filename, lec.relative_path)
        if not pdf_file.exists():
            self.course_repo.update_lecture_upload_status(
                course.code, lec.no, "failed", error_message=f"File not found: {lec.filename}"
            )
            return

        await self._perform_lecture_upload(course.code, notebook_id, lec, pdf_file)

    async def setup_notebook_and_sources(self, course_code: str) -> Course:
        """Ensure Google Gemini Notebook notebook is created and all PDFs are uploaded.

        Args:
            course_code: Course code identifier.

        Returns:
            Updated Course entity with notebook_id and source_ids populated.

        Raises:
            CourseNotFoundError: If course code does not exist.
            SourceLimitExceededError: If lectures exceed the account's per-notebook source limit.
        """
        course = self.course_repo.get_course(course_code)
        if course is None:
            raise CourseNotFoundError(f"Course not found: {course_code}")
        await self._check_source_limit(course)

        notebook_id, existing_sources = await self._ensure_notebook_id(course)
        for lec in course.lectures:
            await self._upload_single_lecture(course, notebook_id, lec, existing_sources)
        material_pdfs = list_material_source_pdfs(course, self.config.study_layout)
        if material_pdfs:
            await upload_material_sources(
                self.notebooklm_client, notebook_id, material_pdfs, existing_sources
            )

        updated = self.course_repo.get_course(course_code)
        return updated or course

    async def _check_source_limit(self, course: Course) -> None:
        """Refuse courses whose lecture count exceeds Gemini Notebook's per-notebook source limit.

        Args:
            course: Course about to be set up.

        Raises:
            SourceLimitExceededError: When lectures exceed the account's source limit.
        """
        limit = await self.notebooklm_client.get_source_limit()
        total_sources = len(course.lectures) + len(
            list_material_source_pdfs(course, self.config.study_layout)
        )
        if limit is not None and total_sources > limit:
            raise SourceLimitExceededError(
                f"Course {course.code} has {total_sources} sources but this Gemini Notebook "
                f"account allows {limit} sources per notebook; split the course folder"
            )

    async def _ensure_preview_quota(self, state: dict[str, Any]) -> dict[str, Any] | None:
        """Lazily read Gemini Notebook quota once across a folder preview batch.

        Args:
            state: Mutable dict caching `loaded` flag and `data`.

        Returns:
            Quota dictionary or None if unavailable.
        """
        if not state["loaded"]:
            state["data"] = await read_quota_or_none(self.notebooklm_client)
            state["loaded"] = True
        quota: dict[str, Any] | None = state["data"]
        return quota

    def _scan_preview_course(self, path: Path, pdf_tools: TextbookPdfProtocol | None) -> Course:
        """Scan a folder for preview, synthesizing chapters when only unsplit textbooks exist.

        Args:
            path: Resolved candidate course folder.
            pdf_tools: Optional PDF outline reader for unsplit textbook previews.

        Returns:
            Course entity with existing or estimated chapter lectures.
        """
        course = scan_course_directory(path)
        if course.lectures or pdf_tools is None:
            return course
        chapters = preview_unsplit_textbook_chapters(path, self.config.study_layout, pdf_tools)
        if not chapters:
            return course
        synth = [
            Lecture(
                no=c["no"],
                topic=c["topic"],
                filename=c["filename"],
                relative_path=c["filename"],
                sha256="",
            )
            for c in chapters
        ]
        return replace(course, lectures=synth)

    async def _preview_single_folder(
        self,
        raw: str,
        quota_state: dict[str, Any],
        filters: tuple[list[str] | None, list[str] | None],
        pdf_tools: TextbookPdfProtocol | None = None,
    ) -> dict[str, Any]:
        """Scan and build a preview entry for one candidate course folder.

        Args:
            raw: User-provided directory path string.
            quota_state: Cached quota lookup state across the batch.
            filters: Tuple of (chapter_artifacts, course_artifacts).
            pdf_tools: Optional PDF outline reader for unsplit textbook previews.

        Returns:
            Preview dictionary describing validity, lectures, and quota estimate.
        """
        path = Path(raw).expanduser().resolve()
        if not path.exists() or not path.is_dir():
            return {
                "folder_path": str(path),
                "is_valid": False,
                "error": f"Folder does not exist or is not a directory: {raw}",
            }
        try:
            course = self._scan_preview_course(path, pdf_tools)
            types = preview_job_types(course, filters[0], filters[1])
            plan = estimate_quota_plan(types, await self._ensure_preview_quota(quota_state))  # ISSUE-008
            lecs = [{"no": lec.no, "topic": lec.topic, "filename": lec.filename} for lec in course.lectures]
            return {
                "folder_path": str(path),
                "is_valid": True,
                "error": None,
                "course_code": course.code,
                "course_name": course.name,
                "lecture_count": len(course.lectures),
                "estimated_jobs": len(types),
                **plan,
                "lectures": lecs,
            }
        except Exception as err:
            logger.warning("course_onboarding: handled error: %s", err, exc_info=True)
            return {"folder_path": str(path), "is_valid": False, "error": str(err)}

    async def preview_course_folders(
        self,
        folder_paths: list[str],
        chapter_artifacts: list[str] | None = None,
        course_artifacts: list[str] | None = None,
        pdf_tools: TextbookPdfProtocol | None = None,
    ) -> list[dict[str, Any]]:
        """Inspect candidate folders and preview lecture extraction without saving to database.

        Args:
            folder_paths: List of directory paths on the local filesystem.
            chapter_artifacts: Optional custom selected chapter artifact types.
            course_artifacts: Optional custom selected course-wide artifact types.
            pdf_tools: Optional PDF outline reader for unsplit textbook previews.

        Returns:
            List of preview structures detailing course codes, lectures, and quota estimate.
        """
        quota_state: dict[str, Any] = {"loaded": False, "data": None}
        filters = (chapter_artifacts, course_artifacts)
        return [
            await self._preview_single_folder(raw, quota_state, filters, pdf_tools=pdf_tools)
            for raw in folder_paths
        ]

    def _register_single_course_folder(
        self, raw: str, prof_enum: ProfileName, opts: dict[str, Any]
    ) -> dict[str, Any]:
        """Scan, save, apply initial options, and enqueue jobs for one folder.

        Args:
            raw: Filesystem path string for the course folder.
            prof_enum: Resolved ProfileName enum.
            opts: Course registration keyword options.

        Returns:
            Summary dict for the registered course.
        """
        paused = bool(opts.get("paused", False))
        prepared = prepare_course_for_registration(raw, prof_enum, opts, self.config)
        pdf_tools = opts.get("pdf_tools")
        if not prepared.lectures and pdf_tools is not None and prepared.source_dir:
            split_count = auto_split_unsplit_textbooks(
                Path(prepared.source_dir), self.config.study_layout, pdf_tools
            )
            if split_count > 0:
                prepared = prepare_course_for_registration(raw, prof_enum, opts, self.config)
        existing = self.course_repo.get_course(prepared.code)
        course = keep_lecture_source(prepared, existing, self.config.study_layout)  # SPEC-025 R4a
        self.course_repo.save_course(course)
        # Hold the course while settings are applied, so no job starts with the old ones.
        self.course_repo.set_course_paused(course.code, True)
        if opts.get("options"):
            self.course_settings.set_options(course.code, opts["options"])
        enqueued = self.enqueue_course_artifacts(course.code)
        self.course_repo.set_course_paused(course.code, paused)
        return {
            "code": course.code,
            "name": course.name,
            "profile": course.profile.value,
            "language": course.language,
            "lecture_count": len(course.lectures),
            "enqueued_jobs": enqueued,
            "paused": paused,
        }

    def add_course_folders(
        self, folder_paths: list[str], profile: str = "full", **options: Any
    ) -> list[dict[str, Any]]:
        """Register course directories and enqueue artifact generation tasks.

        Args:
            folder_paths: List of filesystem paths to course lecture folders.
            profile: Generation profile ('full', 'quiz-only', 'exam-prep').
            **options: Optional `chapter_artifacts`, `course_artifacts`, `language`,
                `paused`, `reuse_notebook`, and `options` dictionary.

        Returns:
            List of dictionaries describing newly registered courses and enqueued job counts.
        """
        prof_enum = ProfileName(profile) if profile in ProfileName._value2member_map_ else ProfileName.FULL
        return [self._register_single_course_folder(raw, prof_enum, options) for raw in folder_paths]
