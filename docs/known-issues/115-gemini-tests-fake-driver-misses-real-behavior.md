# ISSUE-115：Gemini 筆記的測試用假驅動，涵蓋不到真實網頁的行為

- **狀態**：🔴 未解決 (Open)
- **發現日期**：2026-12-23
- **Agent**：`claude-code`
- **任務**：`TASK-002`
- **相關紀錄**：ISSUE-107、ISSUE-111、ISSUE-112、ISSUE-113、ISSUE-114、ISSUE-116、ISSUE-117（同一次 Gemini 網頁版根因分析，TASK-002）；ISSUE-120（CDP 層邊界問題）；ADR-030（CDP 與 Playwright 取捨）

## 1. 現象

測試全綠，真實執行卻一再失敗：

- 2026-12-13：`NotePipelineService` 呼叫的 `open_chapter_chat`、`set_model`、`rename_chat`、`send_prompt_and_read` 在真實 `GeminiWebDriver` 上根本不存在，單元測試因為用假物件而全數通過（commit `885dd59` 才補上，並加了 `tests/test_gemini_web_driver_contract.py`）。
- 2026-12-21：ISSUE-107、ISSUE-111、ISSUE-112 的問題（自動化停滯、讀太早、背景視窗剪貼簿）沒有任何測試能重現；`tests/gemini/test_cdp_page.py` 只測指令有送出，沒測 WebSocket 分段、事件夾雜、導覽競態。

- **影響範圍**：每一個 Gemini 網頁版的修正只能靠真實帳號手動試，試一次就算「已驗證」。

## 2. 根本原因

1. 假驅動回傳的是「理想的完整回覆」，沒有模擬串流中的半段內容、生成指示器、剪貼簿失敗、改版後找不到元素等狀態。
2. 沒有保存去識別化的真實 DOM 快照當測試素材（RULE-CODE-097 要求失敗時存快照，但沒有轉成 fixture 的流程）。
3. `cdp_transport.py:132-153` 的訊息組裝、`cdp_page.py:125-140` 的 `goto` 等待都沒有邊界測試。

## 3. 修正或規避方式

未修正。建議：假頁面支援「回覆分 N 次出現」「指示器提早消失」「剪貼簿丟例外」三種模式；每次真實失敗的 `dom_fallback_*.html` 去識別化後放進 `tests/fixtures/gemini/` 當回歸素材；CDP 傳輸層補分段訊息與事件夾雜的單元測試（RULE-CODE-096）。修正時加 `Refs: ISSUE-115`。

## 4. 防回歸

TODO（修正時補）：上述三種假頁面模式各一個測試；`cdp_transport` 分段訊息測試。
