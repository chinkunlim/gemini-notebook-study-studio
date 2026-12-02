"""Per-request database sessions: scoped registries keyed by a context variable and the middleware that
releases them (SPEC-030 R8).
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from contextvars import ContextVar
from typing import Any, cast

from fastapi import Request, Response
from sqlalchemy.orm import Session, scoped_session, sessionmaker
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger(__name__)


# Each HTTP request gets its own database session, released when the request ends. Without this,
# sessions were per thread: FastAPI's thread pool kept one open connection per worker thread and
# the pool ran out ("QueuePool limit reached") after enough requests. Refs: ISSUE-023
_DB_SCOPE: ContextVar[object] = ContextVar("db_scope", default="background")


_SCOPED_REGISTRIES: list[scoped_session[Session]] = []


def request_scoped(factory: sessionmaker[Session]) -> scoped_session[Session]:
    """Create a session registry whose sessions live for one request (or the background scope).

    Args:
        factory: Session factory.

    Returns:
        Scoped session registry, also remembered so the request middleware can release it.
    """
    registry = scoped_session(factory, scopefunc=_DB_SCOPE.get)
    _SCOPED_REGISTRIES.append(registry)
    return registry


class DbSessionScopeMiddleware(BaseHTTPMiddleware):
    """Give every request its own session scope and close the sessions when it finishes."""

    async def dispatch(self, request: Request, call_next: Callable[[Request], Any]) -> Response:
        """Run the request inside a fresh session scope.

        Args:
            request: Incoming HTTP request.
            call_next: Next request handler in pipeline.

        Returns:
            HTTP response from downstream handler.
        """
        token = _DB_SCOPE.set(object())
        try:
            res = await call_next(request)
            return cast(Response, res)
        finally:
            for registry in _SCOPED_REGISTRIES:
                registry.remove()
            _DB_SCOPE.reset(token)
