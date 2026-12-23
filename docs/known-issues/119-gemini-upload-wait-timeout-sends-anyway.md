# ISSUE-119：Gemini 上傳 PDF 逾時不報錯，照樣送出沒有附檔的提示詞

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-23
- **Agent**：`claude-code`
- **任務**：`TASK-002`
- **相關紀錄**：ISSUE-107、ISSUE-113

## 1. 現象

`adapters/gemini/chat_actions.py::_wait_upload_chip_ready` 最多等 25 秒；上傳預覽標籤一直沒出現檔名、或進度圈一直在轉，時間到就直接 `return`，接著送出提示詞。

- **錯誤訊息**：無（只有 debug log `upload_files_wait probe skipped`）
- **重現步驟**：上傳大檔或網路慢、或 Gemini 改了預覽標籤的元素名稱，讓 25 秒內看不到完成狀態。
- **影響範圍**：Gemini 在沒有附檔的情況下回答，內容和課本無關或很空泛；`step_validator` 只檢查格式，擋不住。

## 2. 根本原因

等待迴圈結束後沒有區分「等到了」和「時間到」，兩種都正常返回；呼叫端 `upload_files` 也沒有回傳值可以檢查。

## 3. 修正或規避方式

`_wait_upload_chip_ready` 新增 `error_cls` 參數，逾時拋出 `GeminiAutomationError`（訊息帶最後狀態：uploading／empty chip／no chip／probe error），章節標記失敗，不送出提示詞。程式碼註解：`Refs: ISSUE-119`。

注意：預覽標籤選擇器 `uploader-file-preview` 仍是寫死的（ISSUE-113）。Gemini 改版後如果這個選擇器失效，現在會變成每次上傳都報錯，而不是默默送出；看到這個錯誤時先檢查選擇器。

## 4. 防回歸

- `tests/gemini/test_gemini_upload_wait.py::GeminiUploadWaitTest::test_upload_never_ready_raises`
- `tests/gemini/test_gemini_upload_wait.py::GeminiUploadWaitTest::test_ready_chip_returns`
