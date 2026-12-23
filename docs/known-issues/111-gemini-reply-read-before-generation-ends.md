# ISSUE-111：Gemini 網頁版的回覆在生成結束前就被讀走

- **狀態**：🟡 已規避 (Mitigated)
- **發現日期**：2026-12-23
- **Agent**：`claude-code`
- **任務**：`TASK-002`
- **相關紀錄**：ISSUE-107、ISSUE-112、ISSUE-113、ISSUE-114、ISSUE-115、ISSUE-116、ISSUE-117（同一次 Gemini 網頁版根因分析，TASK-002）；ADR-030（CDP 與 Playwright 取捨）

## 1. 現象

NoteStudio 用 Gemini 網頁版生成筆記時，模組反覆因為「缺少結束標記 `[END_OF_NOTE]`，輸出可能遭到截斷」被標成 `failed`；存下來的模組有的停在句子中間。2026-12-21～22 一門 17 章的課，`ch02`、`ch05`、`ch13`、`ch15` 共失敗 8 次以上，每次都由人工從斷點重新排入；`ch09` 的對話裡 7 個模組其實都已完整生成並帶有結束標記，只是程式讀得太早。

- **錯誤訊息**：`缺少結束標記 [END_OF_NOTE]，輸出可能遭到截斷。`；診斷檔 `DATA_DIR/logs/dom_fallback_*.html` 顯示讀到的是寫到一半的第 8 題。
- **重現步驟**：送出長篇模組（`07_quiz`、`02_outline`），在回覆仍在串流時，最後一則回覆已經有「複製」按鈕或 DOM 文字。
- **影響範圍**：所有走 `gemini_web` 後端的筆記生成；也會讓不完整的內容被當成成功（若截斷點剛好在結束標記之後）。

## 2. 根本原因

「什麼時候算生成完畢」沒有可靠的訊號，程式用三個各自會出錯的推測拼起來：

1. `response_mixin.py:110-112`：開始等待前就先呼叫一次 `copy_via_button()`，只要拿到的文字和送出前的 baseline 不同、長度 ≥ 15 字，就直接回傳，**沒有先確認生成指示器已消失**。
2. `response_mixin.py:131-134`：輪詢時用「複製」按鈕拿到內容就回傳，只有 DOM 備援路徑才要求「連續兩次相同」。複製按鈕在串流中途就可能存在。
3. 「是否還在生成」只看 `generating_indicator` 選擇器（`response_reader.is_response_generating`）。Gemini 改版後選擇器對不上時永遠回傳 False，等於沒有等待。
4. 讀舊回合的防護也會失效：`web_driver.py:309-311` 取 baseline 回覆數失敗時設成 0，之後任何舊回覆都算「新的」。

## 3. 修正或規避方式

**程式已修正（2026-12-23，TASK-002），尚待實機驗證**：`response_mixin.get_last_response_markdown` 不再因為複製按鈕出現就回傳；改成「停止按鈕不見 **且** 頁面上的回覆文字連續 `stable_seconds`（預設 3 秒）不變」才算完成，之後才按複製。結束標記仍由 `step_validator` 檢查。`response_reader.record_send_baselines` 讀不到回覆數量時拋 `GeminiAutomationError`，不再設成 0。要在真實 Gemini 連續兩次整章成功，才改成 🟢 已根治。

原始建議：完成判斷改成「生成指示器消失 **且** 最後一則回覆文字連續 N 次（約 3 秒）不變 **且** 含結束標記」三者同時成立；baseline 取不到時中止而不是設 0；複製路徑與 DOM 路徑用同一個穩定判斷。修正時程式註解加 `Refs: ISSUE-111`。

## 4. 防回歸

- `tests/gemini/test_gemini_response_completion.py::GeminiResponseCompletionTest::test_reply_is_read_only_after_generation_ends`（真 Chromium 假頁面：生成中已有複製按鈕）
- `tests/gemini/test_gemini_response_completion.py::SendBaselineTest::test_unreadable_reply_count_stops_the_send`
- 尚未涵蓋：停止按鈕選擇器失效的情境（ISSUE-113 的選擇器覆寫檔完成後補）。
