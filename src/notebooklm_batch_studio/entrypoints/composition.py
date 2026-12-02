"""One place that builds the services used by the HTTP app and the MCP server (SPEC-032 R21)."""

from __future__ import annotations

import logging
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any, cast

from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker

from notebooklm_batch_studio.adapters.db.repository import CourseRepository, QueueRepository
from notebooklm_batch_studio.adapters.db.session import create_db_engine, session_scope
from notebooklm_batch_studio.adapters.db.study_repository import StudyRepository
from notebooklm_batch_studio.adapters.notebooklm.client import NotebookLMAdapter
from notebooklm_batch_studio.adapters.ollama.client import OllamaClient
from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.domain.repositories import QueueRepositoryProtocol
from notebooklm_batch_studio.entrypoints.app_state import (
    build_learning,
    build_preferences,
    build_qa_notes,
    build_study_plan,
)
from notebooklm_batch_studio.entrypoints.db_scope import request_scoped
from notebooklm_batch_studio.services.learning_service import LearningService
from notebooklm_batch_studio.services.orchestrator import BatchStudioService
from notebooklm_batch_studio.services.preferences_service import PreferencesService
from notebooklm_batch_studio.services.qa_notes_service import QANotesService
from notebooklm_batch_studio.services.study_plan_service import StudyPlanService
from notebooklm_batch_studio.services.study_service import StudyTrackerService

logger = logging.getLogger(__name__)


@contextmanager
def _session_queue_provider(eng: Engine) -> Iterator[QueueRepositoryProtocol]:
    """Yield a scoped QueueRepository for background worker tasks.

    Args:
        eng: SQLAlchemy database engine.

    Yields:
        QueueRepository bound to an active transaction.
    """
    with session_scope(eng) as s:
        yield QueueRepository(s)


def _resolve_service(
    service: BatchStudioService | None,
    cfg: AppConfig,
    engine: Engine | None = None,
) -> BatchStudioService:
    """Resolve or construct orchestrator service.

    Args:
        service: Optional injected service instance.
        cfg: Application configuration.
        engine: Optional shared database engine.

    Returns:
        Active BatchStudioService instance.
    """
    if service is not None:
        return service

    eng = engine or create_db_engine(cfg.database_url)
    session = request_scoped(sessionmaker(bind=eng, expire_on_commit=False))
    return BatchStudioService(
        course_repo=CourseRepository(cast(Session, session)),
        queue_repo=QueueRepository(cast(Session, session)),
        notebooklm_client=NotebookLMAdapter(cfg),
        config=cfg,
        queue_provider=lambda: _session_queue_provider(eng),
        ollama_client=OllamaClient(config=cfg),
    )


def _resolve_study_service(
    study_service: StudyTrackerService | None,
    cfg: AppConfig,
    engine: Engine | None = None,
) -> StudyTrackerService:
    """Resolve or construct study tracking service.

    Args:
        study_service: Optional injected service instance.
        cfg: Application configuration.
        engine: Optional shared database engine.

    Returns:
        Active StudyTrackerService instance.
    """
    if study_service is not None:
        return study_service

    eng = engine or create_db_engine(cfg.database_url)
    session = request_scoped(sessionmaker(bind=eng, expire_on_commit=False))
    study_repo = StudyRepository(cast(Session, session))
    course_repo = CourseRepository(cast(Session, session))
    return StudyTrackerService(study_repo=study_repo, config=cfg, course_repo=course_repo)


@dataclass
class CoreServices:
    """The services every entry point uses (HTTP app state and MCP tools)."""

    service: BatchStudioService
    study_service: StudyTrackerService
    study_plan: StudyPlanService
    learning: LearningService
    preferences: PreferencesService
    qa_notes: QANotesService


def build_core_services(cfg: AppConfig, engine: Engine | None = None, **overrides: Any) -> CoreServices:
    """Build the core services once, the same way for HTTP and MCP (SPEC-032 R21).

    Repositories use request-scoped sessions (one per HTTP request; one per thread in the background
    and in the MCP server), never a session that is already closed.

    Args:
        cfg: Application configuration.
        engine: Shared engine, or None to open one from the configured database URL.
        **overrides: Injected instances (`service`, `study_service`, `study_plan`, `learning`,
            `preferences`, `qa_notes`), mainly for tests.

    Returns:
        CoreServices.
    """
    eng = engine or create_db_engine(cfg.database_url)
    service = _resolve_service(overrides.get("service"), cfg, eng)
    study = _resolve_study_service(overrides.get("study_service"), cfg, eng)
    return CoreServices(
        service=service,
        study_service=study,
        study_plan=overrides.get("study_plan") or build_study_plan(service, study, cfg, eng),
        learning=overrides.get("learning") or build_learning(service, cfg, eng),
        preferences=overrides.get("preferences") or build_preferences(cfg, eng),
        qa_notes=overrides.get("qa_notes") or build_qa_notes(service, cfg, eng),
    )
