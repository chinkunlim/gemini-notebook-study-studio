# ISSUE-107：Playwright connect_over_cdp silently stalls Gemini Web processSession (20261218+)

- **狀態**：🟢 已修復 (Resolved)
- **發現日期**：2026-12-21
- **Agent**：`Antigravity`
- **任務**：`-`

## 1. 現象

從 `2026-12-21` 起，透過 `BrowserSessionManager`（真實 Chrome + `playwright.chromium.connect_over_cdp`）在 Gemini 網頁版送出筆記生成提示詞時，畫面送出後會停在 `https://gemini.google.com/app` 且停止按鈕持續顯示（`mr=0, gen=1`），360 秒後拋出 `GeminiAutomationError: 等待 Gemini 生成超時 (360s)`；而在使用者自己的瀏覽器手動送出則可正常生成。

- **錯誤訊息**：`GeminiAutomationError: 等待 Gemini 生成超時 (360s)`（`response_mixin.py:135`）
- **重現步驟**：透過 `BrowserSessionManager.open_driver()` 開啟 `gemini.google.com/app` 並送出任意提示詞（即使不帶 PDF 亦同）。
- **影響範圍**：所有走 `NoteBackend.GEMINI_WEB` 的筆記生成流程。

## 2. 根本原因

Google 於 `20261218` 版 Gemini 網頁前端將生成傳輸改為 `geminiweb-pa.clients6.google.com/v1/processSession`。當 Playwright 透過 `connect_over_cdp` 連線至 Chrome 時，會自動注入 `Runtime.enable` 與 Utility World 腳本，導致 Gemini 前端的反自動化檢查偵測並靜默阻斷 `processSession` 回傳串流資料。此外，`chat_actions.upload_files` 固定只等待 4 秒，對 5.8 MB 等較大 PDF 尚未完成上傳即點擊送出。

## 3. 修正或規避方式

1. 新增純 Python WebSocket 原生 CDP 頁面轉接器 [`cdp_page.py`](../../src/notebooklm_batch_studio/adapters/gemini/cdp_page.py)（不送出 `Runtime.enable`），並讓 `BrowserSessionManager._create_browser_and_page` / `open_driver` 改用 `connect_cdp_page`（`Refs: ISSUE-107`）。
2. 在 [`chat_actions.py`](../../src/notebooklm_batch_studio/adapters/gemini/chat_actions.py) 新增 `_wait_upload_chip_ready`，上傳後等待預覽標籤出現再送出（最長 15 秒）。

## 4. 防回歸

- [`tests/gemini/test_cdp_page.py`](../../tests/gemini/test_cdp_page.py)
- [`tests/gemini/test_browser_session.py`](../../tests/gemini/test_browser_session.py)
- [`tests/gemini/test_playwright_startup_timeout.py`](../../tests/gemini/test_playwright_startup_timeout.py)
