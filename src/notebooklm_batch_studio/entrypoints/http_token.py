"""Token for requests that reach the server through a non-local host name (SPEC-031 R20, SPEC-033 R9).

Opening the page from a phone through Tailscale makes it reachable beyond this Mac. When
`HTTP_API_TOKEN` is set, a request whose Host is not 127.0.0.1 / localhost must carry either
`Authorization: Bearer <token>` (API clients) or a device session cookie. Visiting any page once with
`?token=<token>` registers that device (its own random session; the cookie never holds the token),
then redirects to the same page without the token in the address. Each device can be listed and revoked
on its own (設計與自訂 → 遠端裝置, HTTP, MCP). Ten wrong tokens from one source within ten minutes answer
429 until the window passes. Requests to 127.0.0.1 are unchanged; tokens are compared in constant time and
never logged. (The Host header, not the client address, decides: `tailscale serve` forwards from
127.0.0.1.)
"""

from __future__ import annotations

import hmac
import logging
import time
from collections import deque
from collections.abc import Callable
from typing import Any
from urllib.parse import urlencode

from fastapi import Request, Response
from fastapi.responses import JSONResponse, RedirectResponse
from starlette.middleware.base import BaseHTTPMiddleware

from notebooklm_batch_studio.adapters.db.remote_device_repository import RemoteDeviceRepository
from notebooklm_batch_studio.entrypoints.http_conventions import error_body
from notebooklm_batch_studio.services.remote_devices import device_label

logger = logging.getLogger(__name__)

LOCAL_HOSTS = frozenset({"127.0.0.1", "localhost", "[::1]", "::1", "testserver"})
SESSION_COOKIE = "nbs_session"
LEGACY_COOKIE = "nbs_token"  # before SPEC-033 the cookie held the token itself; upgraded on first use
MAX_FAILURES = 10
WINDOW_SECONDS = 600
COOKIE_DAYS = 30


def _host(request: Request) -> str:
    """Host name of the request without the port.

    Args:
        request: Incoming request.

    Returns:
        Lower-case host name.
    """
    host = request.headers.get("host", "").lower()
    return host if host.startswith("[") else host.split(":")[0]


def _source(request: Request) -> str:
    """Where a request comes from, for counting wrong tokens.

    Args:
        request: Incoming request.

    Returns:
        First X-Forwarded-For address, else the client address.
    """
    forwarded = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
    return forwarded or (request.client.host if request.client else "unknown")


class FailureLimiter:
    """Counts wrong tokens per source in a sliding window."""

    def __init__(self, limit: int = MAX_FAILURES, window: float = WINDOW_SECONDS) -> None:
        """Set the limit.

        Args:
            limit: Wrong tokens allowed in the window.
            window: Window length in seconds.
        """
        self.limit, self.window = limit, window
        self._fails: dict[str, deque[float]] = {}

    def _recent(self, source: str, now: float) -> deque[float]:
        """Failures of one source inside the window.

        Args:
            source: Source address.
            now: Current monotonic time.

        Returns:
            Timestamps (old ones dropped).
        """
        fails = self._fails.setdefault(source, deque())
        while fails and now - fails[0] > self.window:
            fails.popleft()
        return fails

    def blocked(self, source: str, now: float | None = None) -> bool:
        """Whether a source used up its wrong tokens.

        Args:
            source: Source address.
            now: Current monotonic time (tests pass one).

        Returns:
            True when blocked.
        """
        return len(self._recent(source, time.monotonic() if now is None else now)) >= self.limit

    def fail(self, source: str, now: float | None = None) -> None:
        """Record a wrong token.

        Args:
            source: Source address.
            now: Current monotonic time.
        """
        stamp = time.monotonic() if now is None else now
        self._recent(source, stamp).append(stamp)


class RemoteTokenMiddleware(BaseHTTPMiddleware):
    """Require a device session or the API token from non-local host names when a token is configured."""

    def __init__(self, app: Any, token: str) -> None:
        """Remember the token.

        Args:
            app: The ASGI app.
            token: Configured `HTTP_API_TOKEN` (empty disables the check).
        """
        super().__init__(app)
        self.token = token
        self.limiter = FailureLimiter()

    def _matches(self, value: str | None) -> bool:
        """Constant-time comparison with the configured token.

        Args:
            value: Presented token.

        Returns:
            True when it matches.
        """
        return bool(value) and hmac.compare_digest(str(value).encode(), self.token.encode())

    @staticmethod
    def _devices(request: Request) -> RemoteDeviceRepository:
        """Device storage on the app's database.

        Args:
            request: Incoming request.

        Returns:
            Repository.
        """
        return RemoteDeviceRepository(request.app.state.session_factory)

    @staticmethod
    def _set_session(request: Request, response: Response, raw: str) -> None:
        """Put the device session cookie on a response (Secure only over https).

        Args:
            request: Incoming request.
            response: Outgoing response.
            raw: Session value.
        """
        https = request.url.scheme == "https" or request.headers.get("x-forwarded-proto", "") == "https"
        response.set_cookie(
            SESSION_COOKIE, raw, httponly=True, samesite="strict", secure=https, max_age=COOKIE_DAYS * 86400
        )

    def _sign_in(self, request: Request) -> Response:
        """Register this device and redirect to the address without the token.

        Args:
            request: Request carrying a correct `?token=`.

        Returns:
            303 redirect that sets the session cookie.
        """
        _, raw = self._devices(request).create(device_label(request.headers.get("user-agent", "")))
        rest = urlencode([(k, v) for k, v in request.query_params.multi_items() if k != "token"])
        response = RedirectResponse(request.url.path + (f"?{rest}" if rest else ""), status_code=303)
        self._set_session(request, response, raw)
        response.delete_cookie(LEGACY_COOKIE)
        return response

    async def _upgrade_legacy(self, request: Request, call_next: Callable[[Request], Any]) -> Response:
        """A device still holding the old token cookie gets its own session and loses the old cookie.

        Args:
            request: Request with a valid legacy cookie.
            call_next: Next handler.

        Returns:
            The response with the new cookie.
        """
        _, raw = self._devices(request).create(device_label(request.headers.get("user-agent", "")))
        response: Response = await call_next(request)
        self._set_session(request, response, raw)
        response.delete_cookie(LEGACY_COOKIE)
        return response

    def _refuse(self, request: Request, presented: bool) -> JSONResponse:
        """401 (or 429 after too many wrong tokens).

        Args:
            request: Incoming request.
            presented: Whether a credential was presented (and was wrong).

        Returns:
            Error response.
        """
        source = _source(request)
        if presented:
            self.limiter.fail(source)
        logger.warning(
            "Rejected remote request host=%s path=%s presented=%s",
            _host(request),
            request.url.path,
            presented,
        )
        if not presented and self.limiter.blocked(source):
            return JSONResponse(
                error_body(429, "錯誤的 token 太多次，請 10 分鐘後再試"),
                status_code=429,
                media_type="application/json; charset=utf-8",
            )
        body = error_body(401, "需要 API token")
        body["hint"] = "在網址後面加上 ?token=<HTTP_API_TOKEN> 開啟一次，這台裝置之後會記住。"
        return JSONResponse(body, status_code=401, media_type="application/json; charset=utf-8")

    async def dispatch(self, request: Request, call_next: Callable[[Request], Any]) -> Response:
        """Let local requests through; check the device session or token for remote host names.

        Args:
            request: Incoming request.
            call_next: Next handler.

        Returns:
            The response, a redirect that sets the cookie, 401 or 429.
        """
        if not self.token or _host(request) in LOCAL_HOSTS:
            return await call_next(request)  # type: ignore[no-any-return]
        if self.limiter.blocked(_source(request)):
            return self._refuse(request, presented=False)
        query_token = request.query_params.get("token")
        if query_token is not None:
            return self._sign_in(request) if self._matches(query_token) else self._refuse(request, True)
        bearer = request.headers.get("authorization", "")
        if bearer.lower().startswith("bearer "):
            if self._matches(bearer[7:]):
                return await call_next(request)  # type: ignore[no-any-return]
            return self._refuse(request, presented=True)
        session = request.cookies.get(SESSION_COOKIE)
        if session and self._devices(request).active_id(session):
            return await call_next(request)  # type: ignore[no-any-return]
        legacy = request.cookies.get(LEGACY_COOKIE)
        if legacy and self._matches(legacy):
            return await self._upgrade_legacy(request, call_next)
        return self._refuse(request, presented=bool(session or legacy))
