"""Build the services kept on app.state (study plan, learning, preferences, QA notes) for the FastAPI app
(SPEC-030 R8).
"""

from __future__ import annotations

import logging
from typing import cast

from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker

from notebooklm_batch_studio.adapters.db.learning_repository import LearningRepository
from notebooklm_batch_studio.adapters.db.notes_repository import QANoteRepository
from notebooklm_batch_studio.adapters.db.preferences_repository import PreferencesRepository
from notebooklm_batch_studio.adapters.db.review_repository import ReviewRepository
from notebooklm_batch_studio.adapters.db.session import create_db_engine
from notebooklm_batch_studio.adapters.web_search import search_web_snippets
from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.entrypoints.db_scope import request_scoped
from notebooklm_batch_studio.services.learning_service import LearningService
from notebooklm_batch_studio.services.orchestrator import BatchStudioService
from notebooklm_batch_studio.services.preferences_service import PreferencesService
from notebooklm_batch_studio.services.qa_notes_service import QANotesService
from notebooklm_batch_studio.services.study_plan_service import StudyPlanDeps, StudyPlanService
from notebooklm_batch_studio.services.study_service import StudyTrackerService

logger = logging.getLogger(__name__)


def build_study_plan(
    service: BatchStudioService, study: StudyTrackerService, cfg: AppConfig, engine: Engine | None
) -> StudyPlanService:
    """Create the study-plan service on the same repositories as the other services.

    Args:
        service: Orchestrator (course / queue repositories and Gemini Notebook client).
        study: Study tracker (quiz attempts and mistakes).
        cfg: Application configuration.
        engine: Shared engine, or None to open one from the configured database URL.

    Returns:
        StudyPlanService.
    """
    session = request_scoped(
        sessionmaker(bind=engine or create_db_engine(cfg.database_url), expire_on_commit=False)
    )
    return StudyPlanService(
        StudyPlanDeps(
            course_repo=service.course_repo,
            queue_repo=service.queue_repo,
            study_repo=study.study_repo,
            review_repo=ReviewRepository(cast(Session, session)),
            notebooklm_client=service.notebooklm_client,
        )
    )


def build_learning(service: BatchStudioService, cfg: AppConfig, engine: Engine | None) -> LearningService:
    """Create the learning service (reader, key points, memory, tutor) with request-scoped storage.

    Args:
        service: Orchestrator (course repository and Gemini Notebook client).
        cfg: Application configuration.
        engine: Shared engine, or None to open one from the configured database URL.

    Returns:
        LearningService.
    """
    session = request_scoped(
        sessionmaker(bind=engine or create_db_engine(cfg.database_url), expire_on_commit=False)
    )
    return LearningService(
        course_repo=service.course_repo,
        learning_repo=LearningRepository(cast(Session, session)),
        notebooklm_client=service.notebooklm_client,
    )


def build_preferences(cfg: AppConfig, engine: Engine | None) -> PreferencesService:
    """Create the web-preferences service with request-scoped storage (ADR-009).

    Args:
        cfg: Application configuration.
        engine: Shared engine, or None to open one from the configured database URL.

    Returns:
        PreferencesService.
    """
    session = request_scoped(
        sessionmaker(bind=engine or create_db_engine(cfg.database_url), expire_on_commit=False)
    )
    return PreferencesService(PreferencesRepository(cast(Session, session)))


def build_qa_notes(service: BatchStudioService, cfg: AppConfig, engine: Engine | None) -> QANotesService:
    """Create the Q&A notes service with request-scoped repository storage.

    Args:
        service: Orchestrator (course repository and Gemini Notebook client).
        cfg: Application configuration.
        engine: Shared engine, or None to open one from configured database URL.

    Returns:
        Configured QANotesService instance.
    """
    session = request_scoped(
        sessionmaker(bind=engine or create_db_engine(cfg.database_url), expire_on_commit=False)
    )
    qa = QANotesService(
        course_repo=service.course_repo,
        notes_repo=QANoteRepository(cast(Session, session)),
        notebooklm_client=service.notebooklm_client,
        config=cfg,
    )
    qa.web_search_fn = search_web_snippets
    return qa
