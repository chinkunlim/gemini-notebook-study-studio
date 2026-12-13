"""HTTP middlewares and static-file helpers for the local FastAPI server (Refs: ISSUE-046, ISSUE-049).

- `HostValidationMiddleware`: blocks DNS-rebinding by accepting only loopback Host headers.
- `SecurityHeadersMiddleware`: adds a Content-Security-Policy and related headers so that
  injected script cannot send data to other hosts, load plugins, or frame the dashboard.
- `NoCacheStaticFiles`: static files that browsers must revalidate.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any, cast

from fastapi import Request, Response
from fastapi.staticfiles import StaticFiles
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger(__name__)

# The dashboard has no inline scripts: events are wired through data-on-* attributes read by
# studio-actions.js (SPEC-030), so scripts are 'self' only and injected markup cannot run code.
# Inline styles come from data-style through studio-styles.js (CSSOM), so style-src is 'self' too (SPEC-031
# R18). The policy also stops
# data leaving for other hosts (connect-src / form-action), plugins, <base> hijacking and foreign framing.
CONTENT_SECURITY_POLICY = "; ".join(
    (
        "default-src 'self'",
        "script-src 'self'",
        "style-src 'self'",
        "img-src 'self' data: blob:",
        "media-src 'self' blob:",
        "font-src 'self' data:",
        "worker-src 'self' blob:",
        # SPEC-038 / ADR-028: the ESP32 Companion bridge on this Mac is the only other destination.
        "connect-src 'self' ws://127.0.0.1:8765",
        "object-src 'none'",
        "base-uri 'none'",
        "form-action 'self'",
        "frame-ancestors 'self'",
    )
)

# Documents this program generates (mind map / report viewer, offline quiz and mind map .html files)
# carry their own inline script so they also work when opened as a file; they get this policy instead
# of the dashboard one. They still cannot send data to other hosts, submit forms, or load plugins.
ARTIFACT_DOCUMENT_CSP = "; ".join(
    (
        "default-src 'self'",
        "script-src 'self' 'unsafe-inline'",
        "style-src 'self' 'unsafe-inline'",
        "img-src 'self' data: blob:",
        "font-src 'self' data:",
        "connect-src 'self'",
        "object-src 'none'",
        "base-uri 'none'",
        "form-action 'none'",
        "frame-ancestors 'self'",
    )
)

SECURITY_HEADERS: dict[str, str] = {
    "Content-Security-Policy": CONTENT_SECURITY_POLICY,
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
}


class HostValidationMiddleware(BaseHTTPMiddleware):
    """Restricts access to local loopback hosts (127.0.0.1 / localhost)."""

    def __init__(self, app: Any, allowed_hosts: tuple[str, ...]) -> None:
        """Initialize middleware with allowed host names.

        Args:
            app: Starlette/FastAPI application.
            allowed_hosts: Tuple of allowed hostname strings.
        """
        super().__init__(app)
        self.allowed_hosts = set(allowed_hosts)

    async def dispatch(self, request: Request, call_next: Callable[[Request], Any]) -> Response:
        """Verify the Host header is present and matches the allowed hosts.

        Args:
            request: Incoming HTTP request.
            call_next: Next request handler in pipeline.

        Returns:
            HTTP response from downstream handler, or 400 when the Host header is missing or untrusted.
        """
        host_header = request.headers.get("host", "").split(":")[0]
        if host_header not in self.allowed_hosts:
            logger.warning("Rejected request with untrusted Host header: %r", host_header)
            return Response(content="Untrusted Host header", status_code=400)
        res = await call_next(request)
        return cast(Response, res)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Attach the Content-Security-Policy and hardening headers to every response."""

    async def dispatch(self, request: Request, call_next: Callable[[Request], Any]) -> Response:
        """Add security headers without overriding ones a route set explicitly.

        Args:
            request: Incoming HTTP request.
            call_next: Next request handler in pipeline.

        Returns:
            The downstream response with security headers.
        """
        response = cast(Response, await call_next(request))
        for name, value in SECURITY_HEADERS.items():
            response.headers.setdefault(name, value)
        return response


class NoCacheStaticFiles(StaticFiles):
    """Static files: versioned links (`?v=<content hash>`, SPEC-032 R12) are immutable for a year;
    unversioned ones must be revalidated, so an updated page never runs with stale CSS / JS.

    Unchanged unversioned files still answer 304 (ETag).
    """

    def file_response(self, *args: Any, **kwargs: Any) -> Response:
        """Serve a file with `Cache-Control: no-cache`.

        Args:
            *args: Passed to StaticFiles.file_response.
            **kwargs: Passed to StaticFiles.file_response.

        Returns:
            The file response with the cache header (immutable when the URL carries `?v=`).
        """
        response = super().file_response(*args, **kwargs)
        scope = args[2] if len(args) > 2 else kwargs.get("scope", {})
        versioned = b"v=" in (scope.get("query_string") or b"")
        response.headers["Cache-Control"] = "public, max-age=31536000, immutable" if versioned else "no-cache"
        return response
