"""Idempotency-Key for POST requests (SPEC-031 R11, hardened by SPEC-032 R6).

The first answer to `(method, path, key)` is stored in the database table `idempotency_keys` for
10 minutes, so a retry gets the same answer instead of spending quota or creating data twice — also
after a restart or from another server process. The key is bound to a SHA-256 of the request body: the
same key with a different body is refused with 422. Only complete answers up to 1 MB with a known
length are stored; larger or streamed answers pass through untouched (and are not replayable).
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
from collections.abc import Callable
from datetime import timedelta
from typing import Any

from fastapi import Request
from fastapi.responses import JSONResponse, Response
from sqlalchemy import delete
from starlette.middleware.base import BaseHTTPMiddleware

from notebooklm_batch_studio.adapters.db.base import utc_now
from notebooklm_batch_studio.adapters.db.idempotency_models import IdempotencyRecord
from notebooklm_batch_studio.entrypoints.http_conventions import error_body

logger = logging.getLogger(__name__)

TTL = timedelta(minutes=10)
MAX_STORED = 1024 * 1024


class IdempotencyMiddleware(BaseHTTPMiddleware):
    """Replay the stored answer of a POST that repeats an Idempotency-Key with the same body."""

    def __init__(self, app: Any) -> None:
        """Wrap the app.

        Args:
            app: The ASGI app.
        """
        super().__init__(app)
        self._locks: dict[str, asyncio.Lock] = {}

    async def dispatch(self, request: Request, call_next: Callable[[Request], Any]) -> Response:
        """Run a keyed POST once; replay or refuse repeats.

        Args:
            request: Incoming request.
            call_next: Next handler.

        Returns:
            The (possibly replayed) response.
        """
        key = request.headers.get("idempotency-key")
        if request.method != "POST" or not key:
            return await call_next(request)  # type: ignore[no-any-return]
        slot = f"POST {request.url.path} {key[:200]}"
        body_hash = hashlib.sha256(await request.body()).hexdigest()
        factory = request.app.state.session_factory
        async with self._locks.setdefault(slot, asyncio.Lock()):
            stored = self._lookup(factory, slot)
            if stored is not None:
                return self._replay(stored, body_hash, request.url.path)
            response = await call_next(request)
            length = int(response.headers.get("content-length") or MAX_STORED + 1)
            if response.status_code >= 500 or length > MAX_STORED:
                return response  # type: ignore[no-any-return]
            data = b"".join([chunk async for chunk in response.body_iterator])
            record = IdempotencyRecord(
                slot=slot,
                body_hash=body_hash,
                status=response.status_code,
                media_type=response.media_type or "",
                body=data,
            )
            self._store(factory, record)
            return Response(data, status_code=response.status_code, headers=dict(response.headers))

    @staticmethod
    def _replay(stored: IdempotencyRecord, body_hash: str, path: str) -> Response:
        """Answer a repeated key: the stored response, or 422 when the body differs.

        Args:
            stored: Stored answer for the key.
            body_hash: SHA-256 of this request's body.
            path: Request path (for the log).

        Returns:
            Replayed response or the 422 error.
        """
        if stored.body_hash != body_hash:
            return JSONResponse(error_body(422, "同一個 Idempotency-Key 不能用在不同的內容"), status_code=422)
        logger.info("Idempotent replay path=%s", path)
        return Response(
            stored.body,
            status_code=stored.status,
            media_type=stored.media_type,
            headers={"Idempotent-Replay": "true"},
        )

    @staticmethod
    def _lookup(factory: Any, slot: str) -> IdempotencyRecord | None:
        """Drop expired keys and return the stored answer for `slot`.

        Args:
            factory: Session factory.
            slot: `POST path key`.

        Returns:
            The stored row, or None.
        """
        with factory() as db:
            db.execute(delete(IdempotencyRecord).where(IdempotencyRecord.created_at < utc_now() - TTL))
            db.commit()
            row: IdempotencyRecord | None = db.get(IdempotencyRecord, slot)
            if row is not None:
                db.expunge(row)
            return row

    @staticmethod
    def _store(factory: Any, record: IdempotencyRecord) -> None:
        """Remember the first answer (another process may have stored it first; that one wins).

        Args:
            factory: Session factory.
            record: Answer to keep (slot, body hash, status, media type, body).
        """
        with factory() as db:
            if db.get(IdempotencyRecord, record.slot) is not None:
                return
            db.add(record)
            db.commit()
