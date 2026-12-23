# ISSUE-114：筆記生成固定逾時、沒有單步重試，失敗要人工改狀態檔接續，批次還保留視窗 180 秒

- **狀態**：🔴 未解決 (Open)
- **發現日期**：2026-12-23
- **Agent**：`claude-code`
- **任務**：`TASK-002`
- **相關紀錄**：ISSUE-107、ISSUE-111、ISSUE-112、ISSUE-113、ISSUE-115、ISSUE-116、ISSUE-117（同一次 Gemini 網頁版根因分析，TASK-002）；ADR-030（CDP 與 Playwright 取捨）

## 1. 現象

2026-12-21～22 使用者連續問了十多次「檢查進度」「繼續跑」「Gemini 卡住了」。每次某個模組逾時（360 秒）或缺結束標記，整章就變成 `failed`，要由 Agent 手動把該章從斷點改回 `pending`；Gemini 偶發的「I seem to be encountering an error」也一樣讓整章停下。每章結束（不論成功或失敗）都還要等 180 秒視窗檢視時間，下一章才開始。

- **錯誤訊息**：`等待 Gemini 生成超時 (360s)`；`視窗模式：任務結束，保持視窗於桌面供檢視（手動關閉或 180 秒後退出）`
- **影響範圍**：無人值守的批次幾乎不可能一次跑完；每章多耗 3 分鐘。

## 2. 根本原因

1. `note_pipeline_service.py:237`：除了 `02_outline`，逾時寫死 360 秒，不讀設定、不依模型（深度思考模型常超過）調整。
2. `note_pipeline_service.py:423-447`：非 soft-fail 的步驟一失敗就整章 `failed`，沒有「同一步重試一次」或「開新對話重送」的策略；暫時性錯誤回覆與真正的內容問題用同一種處理。
3. `note_scheduler.py`：`failed` 的章節沒有自動或 API 層的「從斷點重試」，Agent 只能直接改 `state/note_schedule.json`。
4. `adapters/note_driver_factory.py:53`：批次也用 `headless=False, auto_close=False`，`browser_session.py` 的 `_teardown_driver_session` 因此每章等 180 秒。
5. 沒有重試上限與「連續失敗就停下來通知使用者」的條件，所以變成使用者一直來問進度。

## 3. 修正或規避方式

**部分修正（2026-12-23，TASK-002）**：`adapters/note_driver_factory.py` 批次改用 `auto_close=True`，章節結束立即關分頁，不再保留 180 秒。逾時設定化、單步重試、`retry_failed` 工具仍未做（ROADMAP R-19）。

其餘建議：逾時改由設定提供並依模型分級；每步最多自動重試 1～2 次（暫時性錯誤重送、截斷就開新對話重送），超過才標 `failed` 並進 `needs_review`；提供 `retry_failed` 的 API／MCP 工具（接續已完成模組）；批次一律 `auto_close=True`，視窗保留只用在手動單章測試。修正時加 `Refs: ISSUE-114`。

## 4. 防回歸

- `tests/test_note_driver_factory_batch.py::NoteDriverFactoryBatchTest::test_gemini_web_driver_options_auto_close`：批次 driver 選項必須 `auto_close=True`。
- 待補（單步重試完成時）：假驅動第一次回傳暫時性錯誤、第二次成功，斷言章節為 `done`。
