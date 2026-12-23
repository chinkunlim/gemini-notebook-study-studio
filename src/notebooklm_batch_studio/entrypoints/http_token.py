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
from urllib.parse import parse_qs, urlencode

from fastapi import Request, Response
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from starlette.middleware.base import BaseHTTPMiddleware

from notebooklm_batch_studio.adapters.db.remote_device_repository import RemoteDeviceRepository
from notebooklm_batch_studio.entrypoints.http_conventions import error_body
from notebooklm_batch_studio.entrypoints.http_login_page import (
    LOGIN_CSS,
    render_login_html,
    safe_next_path,
)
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


def _wants_html(request: Request) -> bool:
    """Whether the caller is a browser requesting an HTML page rather than an API/MCP client.

    Args:
        request: Incoming HTTP request.

    Returns:
        True when `Accept` includes `text/html` and the path is not an API/MCP route.
    """
    if request.url.path.startswith(("/api/", "/mcp")):
        return False
    return "text/html" in request.headers.get("accept", "").lower()


class RemoteTokenMiddleware(BaseHTTPMiddleware):
    """Require a device session or the API token from non-local host names when a token is configured."""

    def __init__(self, app: Any, token: str, username: str = "", password: str = "") -> None:
        """Remember the token and optional username/password credentials.

        Args:
            app: The ASGI app.
            token: Configured `HTTP_API_TOKEN` (empty disables the check).
            username: Optional login username for browser form auth.
            password: Optional login password for browser form auth.
        """
        super().__init__(app)
        self.token = token
        self.username = username
        self.password = password
        self.limiter = FailureLimiter()

    def _use_password_login(self) -> bool:
        """Whether browser login should use username/password rather than raw token.

        Returns:
            True when both `username` and `password` are configured.
        """
        return bool(self.username and self.password)

    def _matches_credentials(self, username: str, password: str) -> bool:
        """Constant-time check for browser username/password credentials.

        Args:
            username: Submitted username.
            password: Submitted password.

        Returns:
            True when username/password login is configured and both match.
        """
        if not self._use_password_login():
            return False
        u_ok = hmac.compare_digest(username.encode("utf-8"), self.username.encode("utf-8"))
        p_ok = hmac.compare_digest(password.encode("utf-8"), self.password.encode("utf-8"))
        return u_ok and p_ok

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

    def _sign_in(self, request: Request, next_path: str | None = None) -> Response:
        """Register this device and redirect to the address without the token.

        Args:
            request: Request carrying a correct `?token=` or login form submission.
            next_path: Optional explicit relative redirect target.

        Returns:
            303 redirect that sets the session cookie.
        """
        _, raw = self._devices(request).create(device_label(request.headers.get("user-agent", "")))
        if next_path is not None:
            target = safe_next_path(next_path)
        else:
            rest = urlencode([(k, v) for k, v in request.query_params.multi_items() if k != "token"])
            target = request.url.path + (f"?{rest}" if rest else "")
        response = RedirectResponse(target, status_code=303)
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

    def _refuse(
        self,
        request: Request,
        presented: bool,
        clear_session: bool = False,
        next_path: str | None = None,
        error_message: str = "",
    ) -> Response:
        """Return 401 (HTML login page for browsers, JSON for API) or 429 after too many wrong tokens.

        Args:
            request: Incoming request.
            presented: Whether a token credential was presented (and was wrong).
            clear_session: Whether to delete a stale/revoked `nbs_session` cookie.
            next_path: Optional relative redirect path for the login form.
            error_message: Optional error message to show on the HTML login form.

        Returns:
            HTML or JSON error response.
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
        blocked = not presented and self.limiter.blocked(source)
        target = safe_next_path(
            next_path
            if next_path is not None
            else request.url.path + (f"?{request.url.query}" if request.url.query else "")
        )
        response = self._refusal_response(request, target, blocked, error_message)
        if clear_session:
            response.delete_cookie(SESSION_COOKIE)
        return response

    def _refusal_response(self, request: Request, target: str, blocked: bool, error_message: str) -> Response:
        """Build the 429 (too many wrong tokens) or 401 response, HTML for browsers, JSON for API.

        Args:
            request: Incoming request.
            target: Safe relative path the login form returns to.
            blocked: Whether this source is rate-limited.
            error_message: Optional error message to show on the HTML login form.

        Returns:
            HTML or JSON error response.
        """
        status = 429 if blocked else 401
        msg = "錯誤的 token 太多次，請 10 分鐘後再試" if blocked else error_message
        if _wants_html(request):
            html_doc = render_login_html(target, msg, use_password_login=self._use_password_login())
            return HTMLResponse(html_doc, status_code=status)
        body = error_body(429, msg) if blocked else error_body(401, "需要 API token")
        if not blocked:
            body["hint"] = "在網址後面加上 ?token=<HTTP_API_TOKEN> 開啟一次，這台裝置之後會記住。"
        return JSONResponse(body, status_code=status, media_type="application/json; charset=utf-8")

    async def _handle_login_post(self, request: Request) -> Response:
        """Process `POST /_auth/login` form submissions from the remote login page.

        Args:
            request: Incoming form POST request.

        Returns:
            303 redirect on success, or 401/429 login page on failure.
        """
        raw_body = (await request.body()).decode("utf-8", errors="replace")
        form = parse_qs(raw_body)
        submitted_token = (form.get("token") or [""])[0].strip()
        submitted_user = (form.get("username") or [""])[0].strip()
        submitted_pass = (form.get("password") or [""])[0]
        next_path = safe_next_path((form.get("next") or ["/"])[0])
        if self._matches(submitted_token) or self._matches_credentials(submitted_user, submitted_pass):
            return self._sign_in(request, next_path=next_path)
        err_msg = (
            "帳號或密碼不正確，請再試一次。" if self._use_password_login() else "Token 不正確，請再試一次。"
        )
        return self._refuse(
            request,
            presented=True,
            next_path=next_path,
            error_message=err_msg,
        )

    async def dispatch(self, request: Request, call_next: Callable[[Request], Any]) -> Response:
        """Let local requests through; check the device session or token for remote host names.

        Args:
            request: Incoming request.
            call_next: Next handler.

        Returns:
            The response, a redirect that sets the cookie, 401 or 429.
        """
        if request.method == "GET" and request.url.path == "/_auth/login.css":
            return Response(LOGIN_CSS, media_type="text/css; charset=utf-8")
        if not self.token or _host(request) in LOCAL_HOSTS:
            return await call_next(request)  # type: ignore[no-any-return]
        if self.limiter.blocked(_source(request)):
            return self._refuse(request, presented=False)
        if request.method == "POST" and request.url.path == "/_auth/login":
            return await self._handle_login_post(request)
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
        return self._refuse(request, presented=bool(legacy), clear_session=bool(session))
