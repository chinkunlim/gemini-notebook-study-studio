"""Read the latest Gemini answer as Markdown via the copy buttons, with a DOM fallback."""

from __future__ import annotations

import logging
import time
from typing import Any

from notebooklm_batch_studio.adapters.gemini import response_reader
from notebooklm_batch_studio.adapters.gemini.errors import (
    GeminiAutomationError,
)

logger = logging.getLogger(__name__)


class GeminiResponseReader:
    """Read the latest Gemini answer as Markdown via copy buttons (composed by GeminiWebDriver)."""

    def __init__(self, driver: Any) -> None:
        """Initialize reader with its owning GeminiWebDriver instance.

        Args:
            driver: Owning GeminiWebDriver instance.
        """
        self._driver = driver

    def click_and_read_clipboard(self, btn_locator: Any, source_name: str) -> str | None:
        """點擊指定複製按鈕並讀取剪貼簿文字。

        Args:
            btn_locator: 按鈕 Locator 實體。
            source_name: 來源標識（用於日誌與狀態追蹤）。

        Returns:
            若複製成功且長度足夠傳回字串，否則為 None。
        """
        return response_reader.click_and_read_clipboard(self._driver, btn_locator, source_name)

    def try_copy_action_bar(self, target_scope: Any) -> str | None:
        """嘗試透過最後一則回覆動作列之「複製」按鈕讀取內容。

        Args:
            target_scope: 鎖定之最後一則回覆 Locator 範圍。

        Returns:
            若成功傳回 Markdown，否則為 None。
        """
        return response_reader.try_copy_action_bar(self._driver, target_scope)

    def try_copy_code_block(self, target_scope: Any) -> str | None:
        """嘗試透過回覆內「Markdown」程式碼區塊之複製圖示讀取內容。

        Args:
            target_scope: 鎖定之最後一則回覆 Locator 範圍。

        Returns:
            若成功傳回 Markdown，否則為 None。
        """
        return response_reader.try_copy_code_block(self._driver, target_scope)

    def copy_via_button(self) -> str | None:
        """嘗試從最後一則回應的「複製」按鈕讀取剪貼簿文字 (Refs: note-studio ISSUE-058)。

        Returns:
            若複製成功傳回字串，否則為 None。
        """
        return response_reader.copy_via_button(self._driver)

    def read_response_fallback(self) -> str | None:
        """備援機制：直接讀取最後一則回應容器文字並寫入診斷檔。

        Returns:
            若成功傳回字串，否則為 None。
        """
        return response_reader.read_response_fallback(self._driver)

    def is_valid_new_response(self, text: str) -> bool:
        """檢驗擷取文字是否為本輪有效的新生成內容。

        Args:
            text: 擷取之候選文字。

        Returns:
            若為有效新內容則回傳 True，否則為 False。
        """
        if not text or len(text.strip()) < 15:
            return False
        if self._driver._last_sent_prompt and text.strip() == self._driver._last_sent_prompt.strip():
            return False
        baseline = self._driver._baseline_response_text
        if baseline and text.strip() == baseline.strip():
            return False
        return True

    def get_last_response_markdown(self, timeout_seconds: int = 360) -> str:
        """等待生成完成並從最後一則回應的「複製」按鈕獲取原始 Markdown。

        Args:
            timeout_seconds: 最大等待生成時間（秒，預設 360 秒以容納深度思考與長篇教科書分析）。

        Returns:
            未經 DOM 渲染損壞的原始 Markdown 字串。

        Raises:
            GeminiAutomationError: 當無法獲取任何回應內容或等待超時時。
            GeminiQuotaExceededError: 當生成過程中達到配額上限時。
        """
        copied = self.copy_via_button()
        if copied is not None and self.is_valid_new_response(copied):
            return copied

        gen_sel = self._driver.selectors.get("generating_indicator", "")
        start_t = time.time()
        last_log_t = start_t
        prev_dom_fallback: str | None = None
        self._driver._pause(2000, "get_last_response_markdown", sleep_fallback=True)

        while (time.time() - start_t) < timeout_seconds:
            self._driver.assert_quota_available()
            if time.time() - last_log_t >= 30:
                elapsed = int(time.time() - start_t)
                logger.info("Waiting for Gemini response... elapsed %ds / max %ds", elapsed, timeout_seconds)
                last_log_t = time.time()

            if response_reader.is_response_generating(self._driver, gen_sel):
                prev_dom_fallback = None
                self._driver._pause(2000, "get_last_response_markdown", sleep_fallback=True)
                continue

            copied = self.copy_via_button()
            if isinstance(copied, str) and self.is_valid_new_response(copied):
                self._driver._baseline_response_text = copied
                return copied

            fallback = self.read_response_fallback()
            if isinstance(fallback, str) and self.is_valid_new_response(fallback):
                if fallback == prev_dom_fallback:
                    self._driver._baseline_response_text = fallback
                    return fallback
                prev_dom_fallback = fallback

            self._driver._pause(2000, "get_last_response_markdown", sleep_fallback=True)

        raise GeminiAutomationError(f"等待 Gemini 生成超時 ({timeout_seconds}s)")
