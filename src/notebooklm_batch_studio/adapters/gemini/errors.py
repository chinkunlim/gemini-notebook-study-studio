"""Errors raised while driving the Gemini web app (automation failure, quota exceeded)."""

from __future__ import annotations

import logging

from notebooklm_batch_studio.domain.note_pipeline import QuotaExceededError

logger = logging.getLogger(__name__)


class GeminiAutomationError(Exception):
    """Gemini 網頁自動化通用異常。"""


class GeminiQuotaExceededError(GeminiAutomationError, QuotaExceededError):
    """Gemini 配額用盡或遭限流異常。"""
