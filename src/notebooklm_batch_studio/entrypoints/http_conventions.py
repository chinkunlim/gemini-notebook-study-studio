"""HTTP conventions shared by every route (SPEC-031 R10–R12).

- One error shape: every 4xx/5xx body is `{"detail", "code", "hint"}`; `detail` keeps its old value so
  the page and existing clients still work, and an unexpected 500 never shows the exception text.
- `Idempotency-Key`: see `http_idempotency.py` (stored in the database, bound to the request body).
- `/openapi-study.json`: a small OpenAPI with only the learning queries, so a local model in Open WebUI
  chooses among about 15 tools instead of 158.
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from notebooklm_batch_studio.domain.exceptions import (
    ConflictError,
    CourseNotFoundError,
    InvalidInputError,
    NotFoundError,
)
from notebooklm_batch_studio.domain.path_safety import PathSafetyError

logger = logging.getLogger(__name__)

_CODES: dict[int, tuple[str, str]] = {
    400: ("bad_request", "請檢查輸入的內容後再試一次。"),
    401: ("unauthorized", "需要登入或 API token。"),
    403: ("forbidden", "這個路徑或動作不被允許。"),
    413: ("payload_too_large", "送出的內容太大。"),
    404: ("not_found", "找不到這個項目，可能已被移除或代碼打錯。"),
    409: ("conflict", "目前狀態不允許這個動作，請重新整理後再試。"),
    410: ("gone", "這個功能已停用，請改用新的做法。"),
    415: ("unsupported_type", "這種檔案不能在這裡開啟。"),
    422: ("validation_error", "有欄位缺少或格式不對。"),
    429: ("rate_limited", "額度或速率已到上限，等一下再試。"),
    502: ("upstream_error", "Gemini Notebook 或外部服務沒有正常回應，稍後再試。"),
    503: ("unavailable", "服務暫時無法使用，稍後再試。"),
}

STUDY_OPERATIONS = (
    "get_status",
    "list_courses",
    "get_course",
    "get_study_plan",
    "get_due_reviews",
    "get_study_history",
    "get_weaknesses",
    "get_lecture_flashcards",
    "get_memory_strength",
    "get_key_points",
    "get_cram_pack",
    "get_saved_explanations",
    "list_qa_notes",
    "get_learning_record",
    "get_insights",
)


def status_for(exc: BaseException, default: int = 400) -> int:
    """HTTP status for a domain error, chosen by its type, never by its message (SPEC-032 R7).

    Args:
        exc: Raised exception.
        default: Status for other ValueErrors (what the route used before).

    Returns:
        404 for not-found types, 409 for conflicts, the route's 400/422 for invalid input and unsafe
        paths, else `default`.
    """
    if isinstance(exc, (NotFoundError, CourseNotFoundError, FileNotFoundError)):
        return 404
    if isinstance(exc, ConflictError):
        return 409
    if isinstance(exc, (InvalidInputError, PathSafetyError)):
        return default if default in (400, 422) else 400  # keep each route's existing contract
    return default


def http_error(exc: BaseException, default: int = 400) -> HTTPException:
    """HTTPException for a domain error with the status from `status_for`.

    Args:
        exc: Raised exception.
        default: Status for other ValueErrors.

    Returns:
        HTTPException carrying the (Chinese) message.
    """
    return HTTPException(status_code=status_for(exc, default), detail=str(exc))


async def _domain_error(_request: Request, exc: Exception) -> JSONResponse:
    """Answer an uncaught typed domain error with its status.

    Args:
        _request: Request (unused).
        exc: The error.

    Returns:
        JSON error response.
    """
    status = status_for(exc)
    return JSONResponse(error_body(status, str(exc)), status_code=status)


def error_body(status: int, detail: Any) -> dict[str, Any]:
    """Build the shared error body.

    Args:
        status: HTTP status code.
        detail: Original detail (string, or the validation error list).

    Returns:
        `{"detail", "code", "hint"}`.
    """
    code, hint = _CODES.get(status, ("internal_error" if status >= 500 else "error", "請稍後再試。"))
    return {"detail": detail, "code": code, "hint": hint}


async def _http_error(_request: Request, exc: Exception) -> JSONResponse:
    """Render an HTTPException in the shared shape.

    Args:
        _request: Request (unused).
        exc: The raised HTTPException.

    Returns:
        JSON error response with the original status and headers.
    """
    assert isinstance(exc, StarletteHTTPException)
    return JSONResponse(
        error_body(exc.status_code, exc.detail), status_code=exc.status_code, headers=exc.headers
    )


async def _validation_error(_request: Request, exc: Exception) -> JSONResponse:
    """Render a request validation error (422) in the shared shape.

    Args:
        _request: Request (unused).
        exc: The RequestValidationError.

    Returns:
        JSON error response.
    """
    assert isinstance(exc, RequestValidationError)
    # jsonable_encoder: errors may carry the raw input as bytes (SPEC-032 R2)
    return JSONResponse(error_body(422, jsonable_encoder(exc.errors())), status_code=422)


async def _unexpected_error(request: Request, exc: Exception) -> JSONResponse:
    """Log an unexpected exception and answer 500 without its text.

    Args:
        request: Request that failed.
        exc: The exception.

    Returns:
        JSON 500 response.
    """
    logger.error(
        "Unhandled error %s %s: %s", request.method, request.url.path, type(exc).__name__, exc_info=exc
    )
    body = error_body(500, "伺服器內部錯誤")
    body["hint"] = "請稍後再試；如果一直發生，請查看 DATA_DIR/logs/ 的紀錄。"
    return JSONResponse(body, status_code=500)


def study_openapi(app: FastAPI) -> dict[str, Any]:
    """OpenAPI document with only the learning queries in `STUDY_OPERATIONS`.

    Args:
        app: The FastAPI app.

    Returns:
        A copy of the full schema restricted to those operations.
    """
    full = app.openapi()
    paths: dict[str, Any] = {}
    for path, methods in full["paths"].items():
        kept = {m: op for m, op in methods.items() if op.get("operationId") in STUDY_OPERATIONS}
        if kept:
            paths[path] = kept
    info = dict(full["info"], title=f"{full['info']['title']} — 學習查詢")
    return {**full, "info": info, "paths": paths}


def install_conventions(app: FastAPI) -> None:
    """Register the error handlers, the idempotency middleware and `/openapi-study.json`.

    Args:
        app: The FastAPI app.
    """
    app.add_exception_handler(StarletteHTTPException, _http_error)
    app.add_exception_handler(RequestValidationError, _validation_error)
    for typed in (NotFoundError, ConflictError, InvalidInputError, CourseNotFoundError, PathSafetyError):
        app.add_exception_handler(typed, _domain_error)
    app.add_exception_handler(Exception, _unexpected_error)
    from notebooklm_batch_studio.entrypoints.http_idempotency import IdempotencyMiddleware

    app.add_middleware(IdempotencyMiddleware)  # SPEC-032 R6: stored in the database, bound to the body

    @app.get("/openapi-study.json", include_in_schema=False)
    def openapi_study() -> dict[str, Any]:
        """Small OpenAPI for Open WebUI (learning queries only).

        Returns:
            The restricted OpenAPI document.
        """
        return study_openapi(app)
