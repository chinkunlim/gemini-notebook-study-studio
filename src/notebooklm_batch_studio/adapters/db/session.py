"""Engine and session helpers: one place that knows how to connect and how to commit.

`session_scope()` commits when the block succeeds and rolls back on any error, so a
failed request never leaves half-written data.
"""

from __future__ import annotations

import logging
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

logger = logging.getLogger(__name__)

# The web server, the MCP server and `watch` are separate processes writing the same file: WAL lets
# readers continue during a write, and the busy timeout makes a writer wait instead of failing
# with "database is locked" (SPEC-031 R5).
SQLITE_BUSY_TIMEOUT_MS = 5000

# One engine (one connection pool) per database URL in each process (SPEC-033 R10): the web app, its
# MCP mount, literature jobs and background work used to open up to 18 separate pools on the same file.
_ENGINES: dict[str, Engine] = {}
_ENGINES_LOCK = threading.Lock()


def _tune_sqlite(dbapi_conn: Any, _record: Any) -> None:
    """Switch a new SQLite connection to WAL, set the busy timeout and enforce foreign keys.

    Args:
        dbapi_conn: Raw sqlite3 connection.
        _record: SQLAlchemy connection record (unused).
    """
    cur = dbapi_conn.cursor()
    cur.execute("PRAGMA journal_mode=WAL")
    cur.execute(f"PRAGMA busy_timeout={SQLITE_BUSY_TIMEOUT_MS}")
    cur.execute("PRAGMA foreign_keys=ON")  # SQLite leaves foreign keys off unless asked (SPEC-036 R9)
    cur.close()


def create_db_engine(database_url: str) -> Engine:
    """Return the process-wide engine for a database URL, creating it on first use.

    For SQLite files the parent folder is created; `sqlite://` (in memory) uses one shared
    connection so tests and the API see the same data, and is never shared between callers (each
    in-memory database is separate).

    Args:
        database_url: e.g. `sqlite:////Volumes/drive/projects-data/app/db/app.db` or `postgresql+psycopg://user@127.0.0.1/db`.

    Returns:
        The engine.
    """
    if database_url in ("sqlite://", "sqlite:///:memory:"):
        return create_engine(database_url, connect_args={"check_same_thread": False}, poolclass=StaticPool)
    with _ENGINES_LOCK:
        engine = _ENGINES.get(database_url)
        if engine is None:
            engine = _ENGINES[database_url] = _new_engine(database_url)
            logger.debug("Created database engine url=%s", database_url.split("@")[-1])
        return engine


def _new_engine(database_url: str) -> Engine:
    """Build an engine for a file or server database.

    Args:
        database_url: Database URL (not in-memory).

    Returns:
        The engine.
    """
    if database_url.startswith("sqlite:///"):
        Path(database_url.removeprefix("sqlite:///")).parent.mkdir(parents=True, exist_ok=True)
        engine = create_engine(database_url, connect_args={"check_same_thread": False})
        event.listen(engine, "connect", _tune_sqlite)
        return engine
    return create_engine(database_url, pool_pre_ping=True)


def make_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Create the session factory used by repositories.

    Args:
        engine: Engine from `create_db_engine()`.

    Returns:
        A `sessionmaker` that does not expire objects on commit.
    """
    return sessionmaker(bind=engine, expire_on_commit=False)


@contextmanager
def session_scope(target: sessionmaker[Session] | Engine) -> Iterator[Session]:
    """Open a session, commit on success, roll back on error, always close.

    Args:
        target: Session factory from `make_session_factory()` or an `Engine`.

    Yields:
        An open session.

    Raises:
        Exception: Any error from the block is re-raised after rollback.
    """
    if isinstance(target, Engine):
        factory = make_session_factory(target)
    else:
        factory = target

    session = factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
