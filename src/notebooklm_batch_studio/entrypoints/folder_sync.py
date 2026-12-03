"""Background pass every 60 seconds (SPEC-028, SPEC-029), used by the web server and by `watch`.

Each pass: fill in 01–05 for new subject folders and registered courses; add PDFs dropped into
`scratch/literature/` or a course's `Literature_Review/` to the literature list; and send one macOS
notification per new course folder, whole textbook waiting to be split, or missing/changed lecture PDF.
Nothing here registers courses, schedules jobs, splits books, uploads, or calls Gemini or the network.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

from notebooklm_batch_studio.adapters.db.literature_repository import LiteratureRepository
from notebooklm_batch_studio.adapters.db.remote_device_repository import RemoteDeviceRepository
from notebooklm_batch_studio.adapters.db.repository import CourseRepository
from notebooklm_batch_studio.adapters.literature.factory import AdapterLiteratureRuntime
from notebooklm_batch_studio.adapters.pdf_textbook import PypdfTextbookTools
from notebooklm_batch_studio.adapters.system_notify import send_notification
from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.domain.models import CourseStatus
from notebooklm_batch_studio.services.background_scheduler import BackgroundScheduler
from notebooklm_batch_studio.services.data_transfer import retire_old_exports
from notebooklm_batch_studio.services.db_health import check_database
from notebooklm_batch_studio.services.lecture_files import LectureFileChecker
from notebooklm_batch_studio.services.literature.manager import LiteratureManager
from notebooklm_batch_studio.services.new_course_folders import (
    find_new_course_folders,
    sync_new_study_folders,
)
from notebooklm_batch_studio.services.study_alerts import AlertNotifier, collect_alerts
from notebooklm_batch_studio.services.textbook_split import TextbookService

logger = logging.getLogger(__name__)

Sender = Callable[[str, str], object]


def _step(name: str, fn: Callable[[], Any]) -> None:
    """Run one step of the pass; a failure is logged and does not stop the other steps.

    Args:
        name: Step name for the log.
        fn: The step.
    """
    try:
        fn()
    except Exception:
        logger.exception("Background pass step failed: %s", name)


def _alerts(config: AppConfig, session: Any, checker: LectureFileChecker) -> list[tuple[str, str, str]]:
    """Collect the current alerts.

    Args:
        config: Application configuration.
        session: Database session.
        checker: Lecture file checker (keeps its hash cache between passes).

    Returns:
        `(key, title, message)` tuples.
    """
    repo = CourseRepository(session)
    courses = repo.list_courses()
    active = [c.code for c in courses if c.status != CourseStatus.ARCHIVED]
    books = TextbookService(config, repo, PypdfTextbookTools()).pending_textbooks(active)
    return collect_alerts(find_new_course_folders(config, repo), books, checker.issues(courses))


def build_pass(config: AppConfig, session_factory: Any, send: Sender) -> Callable[[], None]:
    """Build one background pass.

    Args:
        config: Application configuration (`notify_on_complete` turns notifications on).
        session_factory: Callable returning a SQLAlchemy session context manager.
        send: `(title, message)` notification sender.

    Returns:
        Zero-argument callable running the pass.
    """
    checker = LectureFileChecker()
    notifier = AlertNotifier(config.study_alerts_path, send)

    def run_once() -> None:
        """Run all steps with one database session."""
        with session_factory() as session:
            repo = CourseRepository(session)
            _step("folders", lambda: sync_new_study_folders(config, repo))
            manager = LiteratureManager(
                config, LiteratureRepository(session), repo, AdapterLiteratureRuntime(config)
            )
            _step("literature", manager.sync_untracked_pdfs)
            if config.notify_on_complete:
                _step("alerts", lambda: notifier.notify_new(_alerts(config, session, checker)))
            session.commit()

    return run_once


DB_HEALTH_INTERVAL = 7 * 24 * 3600.0


def weekly_db_health(config: AppConfig, send: Sender, session_factory: Any = None) -> Callable[[], None]:
    """Build the weekly database check job; a failure sends one macOS notification (SPEC-031 R13).

    The same job removes old remote device records (SPEC-034 R5).

    Args:
        config: Application configuration.
        send: Notification sender `(title, message)`.
        session_factory: Session factory for the device clean-up (None skips it).

    Returns:
        The job.
    """

    def run() -> None:
        """Check integrity, back up, clean old device records, and notify when something is wrong."""
        if session_factory is not None:
            RemoteDeviceRepository(session_factory).purge()
        retire_old_exports(config)  # full-data exports older than 30 days move to deleted/ (SPEC-036)
        result = check_database(config)
        if not result["ok"]:
            send(
                "學習工作室資料庫需要檢查",
                f"每週資料庫檢查結果：{result['status']}（{result['detail'][:80]}）",
            )

    return run


def start_folder_sync(
    config: AppConfig, session_factory: Any, interval: float = 60.0, with_db_health: bool = False
) -> BackgroundScheduler:
    """Start the background scheduler: the study pass now and every `interval` seconds (SPEC-031 R25).

    Args:
        config: Application configuration.
        session_factory: Callable returning a SQLAlchemy session context manager.
        interval: Seconds between study passes.
        with_db_health: Also run the weekly database check (the web server does; `watch` does not).

    Returns:
        The running scheduler (call `stop()` on shutdown).
    """
    scheduler = BackgroundScheduler(config.scheduler_state_path)
    scheduler.add("study-folder-sync", interval, build_pass(config, session_factory, send_notification))
    if with_db_health:
        scheduler.add(
            "db-health",
            DB_HEALTH_INTERVAL,
            weekly_db_health(config, send_notification, session_factory),
            persist=True,
        )
    scheduler.start()
    logger.info("Background study pass started (every %.0fs, db health=%s)", interval, with_db_health)
    return scheduler
