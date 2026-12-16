"""FastAPI HTTP service and web management dashboard for Gemini Notebook 學習工作室.

Exposes RESTful endpoints, auto-generated OpenAPI documentation for AI tools (Open WebUI),
and serves a local browser management dashboard on 127.0.0.1:8768.
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager, contextmanager
from pathlib import Path
from typing import Any

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import Engine
from sqlalchemy.orm import sessionmaker

from notebooklm_batch_studio.adapters.db.literature_repository import LiteratureRepository
from notebooklm_batch_studio.adapters.db.repository import CourseRepository
from notebooklm_batch_studio.adapters.db.session import create_db_engine
from notebooklm_batch_studio.adapters.fonts.google_fonts import GoogleFontsClient
from notebooklm_batch_studio.adapters.literature.factory import AdapterLiteratureRuntime
from notebooklm_batch_studio.adapters.locks import RunLock
from notebooklm_batch_studio.adapters.note_driver_factory import build_gemini_auth_service
from notebooklm_batch_studio.adapters.private_dir import secure_private_files, secure_tree
from notebooklm_batch_studio.adapters.system_notify import send_notification
from notebooklm_batch_studio.config.logging_setup import install_token_redaction, setup_logging
from notebooklm_batch_studio.config.settings import AppConfig, load_config
from notebooklm_batch_studio.entrypoints.composition import (
    _resolve_service,
    _resolve_study_service,
    build_core_services,
)
from notebooklm_batch_studio.entrypoints.db_scope import DbSessionScopeMiddleware
from notebooklm_batch_studio.entrypoints.http.artifacts import artifacts_router
from notebooklm_batch_studio.entrypoints.http.course_identity import course_identity_router
from notebooklm_batch_studio.entrypoints.http.courses import courses_router
from notebooklm_batch_studio.entrypoints.http.data_transfer import data_transfer_router
from notebooklm_batch_studio.entrypoints.http.focus_log import focus_log_router
from notebooklm_batch_studio.entrypoints.http.fonts import fonts_router
from notebooklm_batch_studio.entrypoints.http.gemini_auth import gemini_auth_router
from notebooklm_batch_studio.entrypoints.http.insights import insights_router
from notebooklm_batch_studio.entrypoints.http.learning import learning_router
from notebooklm_batch_studio.entrypoints.http.learning_site import learning_site_router
from notebooklm_batch_studio.entrypoints.http.literature import literature_router
from notebooklm_batch_studio.entrypoints.http.literature_files import literature_files_router
from notebooklm_batch_studio.entrypoints.http.literature_notebook import literature_notebook_router
from notebooklm_batch_studio.entrypoints.http.note_schedule import (
    note_schedule_router,
    register_note_schedule_errors,
)
from notebooklm_batch_studio.entrypoints.http.notebook_login import notebook_login_router
from notebooklm_batch_studio.entrypoints.http.notes import notes_router
from notebooklm_batch_studio.entrypoints.http.notes_custom import notes_custom_router
from notebooklm_batch_studio.entrypoints.http.obsidian_sync import obsidian_sync_router
from notebooklm_batch_studio.entrypoints.http.plan import plan_router
from notebooklm_batch_studio.entrypoints.http.preferences import preferences_router
from notebooklm_batch_studio.entrypoints.http.qa_notes import qa_notes_router
from notebooklm_batch_studio.entrypoints.http.queue import queue_router
from notebooklm_batch_studio.entrypoints.http.remote_artifacts import remote_artifacts_router
from notebooklm_batch_studio.entrypoints.http.remote_devices import remote_devices_router
from notebooklm_batch_studio.entrypoints.http.reverse_import import reverse_import_router
from notebooklm_batch_studio.entrypoints.http.settings import settings_router
from notebooklm_batch_studio.entrypoints.http.study import study_router
from notebooklm_batch_studio.entrypoints.http.study_library import study_library_router
from notebooklm_batch_studio.entrypoints.http.system import system_router
from notebooklm_batch_studio.entrypoints.http.textbooks import textbooks_router
from notebooklm_batch_studio.entrypoints.http_conventions import install_conventions
from notebooklm_batch_studio.entrypoints.http_guard import RequestGuardMiddleware
from notebooklm_batch_studio.entrypoints.http_gzip import SelectiveGZipMiddleware
from notebooklm_batch_studio.entrypoints.http_middleware import (
    HostValidationMiddleware,
    NoCacheStaticFiles,
    SecurityHeadersMiddleware,
)
from notebooklm_batch_studio.entrypoints.http_token import RemoteTokenMiddleware
from notebooklm_batch_studio.entrypoints.mcp_server import build_mcp_server
from notebooklm_batch_studio.entrypoints.note_runtime import build_note_scheduler
from notebooklm_batch_studio.entrypoints.port_check import busy_port_message, port_is_free
from notebooklm_batch_studio.entrypoints.web_template import bundle_response
from notebooklm_batch_studio.entrypoints.web_watch import start_background
from notebooklm_batch_studio.services.completion_notice import course_complete_hook
from notebooklm_batch_studio.services.font_service import FontService
from notebooklm_batch_studio.services.literature.jobs import LiteratureJobRunner
from notebooklm_batch_studio.services.literature.manager import LiteratureManager
from notebooklm_batch_studio.services.orchestrator import BatchStudioService
from notebooklm_batch_studio.services.study_plan_service import StudyPlanService
from notebooklm_batch_studio.services.study_service import StudyTrackerService

logger = logging.getLogger(__name__)


def _build_lifespan(service: BatchStudioService, cfg: AppConfig) -> Callable[[FastAPI], Any]:
    """Create the app lifespan: start the queue (if enabled) and the study folder pass; stop both on shutdown.

    Quota-blocked jobs sit in QUOTA_WAIT until the worker pool's probe loop puts them back to PENDING.

    Args:
        service: Orchestrator whose queue is managed.
        cfg: Application configuration (`auto_start_queue`).

    Returns:
        An async context manager factory accepted by FastAPI(lifespan=...).
    """

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        """Run startup and shutdown hooks around the application's lifetime.

        Args:
            _app: The FastAPI application.

        Yields:
            Control while the application serves requests.
        """
        scheduler = getattr(_app.state, "note_scheduler", None)
        secure_tree(cfg.notebooklm_home)  # sign-in folder: folders 700, files 600 (SPEC-035 R5)
        secure_private_files(cfg.data_dir, cfg.private_files())  # .env, database: 600; DATA_DIR: 700
        stop_background = start_background(_app, cfg)  # SPEC-028/029
        if cfg.auto_start_queue:
            logger.info("AUTO_START_QUEUE is on: starting the job queue and the note schedule")
            service.start_queue()
            if scheduler is not None:
                scheduler.start()  # SPEC-020: approved Gemini chapters continue after restarts
        yield
        stop_background()
        if scheduler is not None:
            scheduler.stop()
        if service.worker_pool is not None:
            await service.worker_pool.stop()

    return lifespan


def _configure_app_state(
    app: FastAPI,
    cfg: AppConfig,
    services: tuple[BatchStudioService, StudyTrackerService, StudyPlanService | None],
    shared_engine: Engine | None,
) -> None:
    """Attach core and optional studio services onto `app.state`.

    Args:
        app: FastAPI application instance.
        cfg: Application configuration.
        services: Tuple of `(batch_service, study_service, optional_study_plan)`.
        shared_engine: Optional shared database engine.
    """
    active_service, active_study, study_plan = services
    core = build_core_services(  # SPEC-032 R21: same assembly as the MCP server
        cfg, shared_engine, service=active_service, study_service=active_study, study_plan=study_plan
    )
    for name in ("service", "study_service", "study_plan", "learning", "preferences", "qa_notes"):
        setattr(app.state, name, getattr(core, name))
    app.state.fonts = FontService(cfg.fonts_dir, GoogleFontsClient())
    app.state.session_factory = sessionmaker(
        bind=shared_engine or create_db_engine(cfg.database_url), expire_on_commit=False
    )
    app.state.literature_jobs = _literature_jobs(cfg, app.state.session_factory)
    app.state.gemini_auth = build_gemini_auth_service(cfg)
    app.state.config = cfg


def _literature_jobs(cfg: AppConfig, session_factory: Any) -> LiteratureJobRunner:
    """Background literature runner whose jobs each get their own database session.

    Args:
        cfg: Application configuration.
        session_factory: SQLAlchemy session factory.

    Returns:
        LiteratureJobRunner.
    """

    @contextmanager
    def _lit_scope() -> Any:
        """Yield a request/thread-scoped `LiteratureManager`."""
        with session_factory() as session:
            yield LiteratureManager(
                cfg, LiteratureRepository(session), CourseRepository(session), AdapterLiteratureRuntime(cfg)
            )

    return LiteratureJobRunner(_lit_scope, lock_path=cfg.literature_job_lock_path, lock_factory=RunLock)


_API_ROUTERS = (
    system_router,
    courses_router,
    artifacts_router,
    obsidian_sync_router,
    remote_artifacts_router,
    queue_router,
    study_router,
    settings_router,
    plan_router,
    learning_router,
    preferences_router,
    qa_notes_router,
    fonts_router,
    reverse_import_router,
    literature_router,
    literature_files_router,
    literature_notebook_router,
    notes_router,
    notes_custom_router,
    gemini_auth_router,
    notebook_login_router,
    study_library_router,
    course_identity_router,
    insights_router,
    focus_log_router,
    textbooks_router,
    note_schedule_router,
    learning_site_router,
    remote_devices_router,
    data_transfer_router,
)


def _register_routes_and_middlewares(app: FastAPI, cfg: AppConfig) -> None:
    """Attach middlewares, MCP mount, static directory, and HTTP API routers.

    Args:
        app: Configured FastAPI application instance.
        cfg: Application configuration.
    """
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(RequestGuardMiddleware, allowed_origins=cfg.http_allowed_origins)  # SPEC-032 R1/R5
    app.add_middleware(
        RemoteTokenMiddleware,
        token=cfg.http_api_token,
        username=cfg.http_login_username,
        password=cfg.http_login_password,
    )  # SPEC-031 R20, SPEC-039 R4
    app.add_middleware(HostValidationMiddleware, allowed_hosts=cfg.http_allowed_hosts)
    app.add_middleware(DbSessionScopeMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(cfg.http_allowed_origins),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    mcp_server = build_mcp_server(
        service=app.state.service,
        study_service=app.state.study_service,
        config=cfg,
        study_plan=app.state.study_plan,
        learning=app.state.learning,
        preferences=app.state.preferences,
        qa_notes=app.state.qa_notes,
        fonts=app.state.fonts,
        literature_jobs=app.state.literature_jobs,
        gemini_auth=app.state.gemini_auth,
        session_factory=app.state.session_factory,
    )
    app.mount("/mcp", mcp_server.streamable_http_app())
    # before the /static mount, which would otherwise answer this path (SPEC-033 R11)
    app.add_api_route("/static/bundle.js", bundle_response, methods=["GET"], include_in_schema=False)
    app.mount("/static", NoCacheStaticFiles(directory=Path(__file__).parent / "static"), name="static")
    for router in _API_ROUTERS:
        app.include_router(router)
    register_note_schedule_errors(app)  # 503 when the schedule file is locked (SPEC-025 R1)


def create_app(
    config: AppConfig | None = None,
    service: BatchStudioService | None = None,
    study_service: StudyTrackerService | None = None,
    study_plan: StudyPlanService | None = None,
) -> FastAPI:
    """Construct and configure the FastAPI application.

    Args:
        config: Application configuration (defaults to loaded config).
        service: Optional pre-configured BatchStudioService instance for testing.
        study_service: Optional pre-configured StudyTrackerService instance.
        study_plan: Optional pre-configured StudyPlanService instance.

    Returns:
        Configured FastAPI instance ready for serving or TestClient testing.
    """
    cfg = config or load_config()
    shared_engine = create_db_engine(cfg.database_url) if (service is None or study_service is None) else None
    active_service = _resolve_service(service, cfg, engine=shared_engine)
    active_study = _resolve_study_service(study_service, cfg, engine=shared_engine)
    app = FastAPI(
        title="Gemini Notebook 學習工作室",
        description="Batch upload PDFs to Gemini Notebook, generate quizzes, mind maps, and audio.",
        version="0.1.0",
        docs_url="/docs",
        openapi_url="/openapi.json",
        lifespan=_build_lifespan(active_service, cfg),
    )
    active_service.course_complete_hook = course_complete_hook(cfg, send_notification)  # SPEC-017
    _configure_app_state(app, cfg, (active_service, active_study, study_plan), shared_engine)
    app.state.note_scheduler = build_note_scheduler(cfg, app.state.session_factory)
    _register_routes_and_middlewares(app, cfg)
    install_conventions(app)  # SPEC-031 R10–R12
    install_token_redaction()  # SPEC-032 R3
    # Outermost: compress last, so inner layers (idempotency replay) see the plain response (SPEC-032 R12)
    app.add_middleware(SelectiveGZipMiddleware)
    return app


def main() -> None:
    """Entrypoint to run the local FastAPI service on 127.0.0.1:8768."""
    config = load_config()
    setup_logging(config.log_level, config.logs_dir if config.log_to_file else None)
    if not port_is_free(config.http_host, config.http_port):
        message = busy_port_message(config.http_host, config.http_port)
        logger.error("Port busy, not starting: %s", message)
        print(message)
        raise SystemExit(1)
    logger.info("Starting Web UI at http://%s:%d", config.http_host, config.http_port)
    uvicorn.run(
        "notebooklm_batch_studio.entrypoints.api:create_app",
        host=config.http_host,
        port=config.http_port,
        factory=True,
        log_level=config.log_level.lower(),
    )


if __name__ == "__main__":
    main()
