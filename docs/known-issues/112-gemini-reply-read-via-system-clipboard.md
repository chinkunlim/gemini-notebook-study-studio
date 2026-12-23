# ISSUE-112：用系統剪貼簿讀 Gemini 回覆，背景視窗會讀到空的、舊的或使用者自己的內容

- **狀態**：🟡 已規避 (Mitigated)
- **發現日期**：2026-12-23
- **Agent**：`claude-code`
- **任務**：`TASK-002`
- **相關紀錄**：ISSUE-107、ISSUE-111、ISSUE-113、ISSUE-114、ISSUE-115、ISSUE-116、ISSUE-117（同一次 Gemini 網頁版根因分析，TASK-002）；ADR-030（CDP 與 Playwright 取捨）

## 1. 現象

Chrome 不在前景時，`navigator.clipboard.readText()` 會丟出例外，程式改走 DOM 備援，存下的模組開頭多出「Gemini said」、Markdown 變成渲染後的純文字（2026-12-21 `ch08` 的 `04_cornell`、`06_feynman`）。之後加了 macOS `pbpaste` 備援，但 `pbpaste` 讀的是整台電腦共用的剪貼簿。

- **錯誤訊息**：`navigator.clipboard.readText failed (...); falling back to pbpaste`（debug log）
- **重現步驟**：批次生成時把 Chrome 切到背景，或在生成期間自己複製任何一段文字。
- **影響範圍**：筆記內容可能是上一個模組、上一章或使用者剛複製的文字；只要長度 ≥ 15 字、且不等於 baseline，就會被當成這一步的輸出存檔。

## 2. 根本原因

讀回覆依賴「點複製按鈕 → 讀剪貼簿」，而剪貼簿是作業系統層級的共用資源，不屬於這個分頁：

1. `response_reader.py:70-87`：瀏覽器 API 失敗時直接 `pbpaste`，沒有確認內容是剛剛按的那一次複製。
2. `web_driver.py:312`：送出前用 `navigator.clipboard.writeText('')` 清空剪貼簿，背景視窗時這一步同樣會失敗（只記 warning），剪貼簿裡留著舊內容。
3. `response_mixin.py:78-94` 的 `is_valid_new_response` 只排除「和 baseline 完全相同」與「和 prompt 相同」，擋不住使用者的內容或上一章的內容。
4. 批次用 `headless=False`（`adapters/note_driver_factory.py:53`），視窗在桌面上，使用者一點別的 App 就失焦。

## 3. 修正或規避方式

**程式已修正（2026-12-23，TASK-002），尚待實機驗證**：剪貼簿（含 `pbpaste` 備援）讀到的文字必須通過 `response_reader.clipboard_matches_dom`：開頭 40 個字（只比文字與數字）要出現在頁面上的回覆文字裡，且長度比例在 0.5～2 倍之間；不一致就記 warning、改用頁面文字並標 `was_dom_fallback=True`。送出前的 baseline 改讀頁面文字，不再點複製按鈕。`pbpaste` 仍保留，但不會再單獨被採用。

原始建議：不要用剪貼簿取內容，改在頁面內讀回覆節點的原始 Markdown（或攔截 `StreamGenerate`／`processSession` 回應），剪貼簿只當最後手段；若保留剪貼簿，必須比對讀到的文字與 DOM 文字的開頭與長度一致才採用，不一致就重試。修正時加 `Refs: ISSUE-112`。

## 4. 防回歸

- `tests/gemini/test_gemini_response_completion.py::GeminiResponseCompletionTest::test_unrelated_system_clipboard_is_not_saved`（`readText` 失敗、`pbpaste` 回傳無關文字）
- `tests/gemini/test_gemini_response_completion.py::GeminiResponseCompletionTest::test_matching_clipboard_markdown_is_kept`
- `tests/gemini/test_gemini_response_completion.py::ClipboardMatchTest`
