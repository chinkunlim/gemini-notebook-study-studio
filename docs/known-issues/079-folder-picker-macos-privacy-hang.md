# ISSUE-079：加入課程精靈的資料夾選擇器在 macOS 隱私權詢問時卡住、沒有任何提示

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-01
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

開啟「加入課程」時，資料夾清單一直空白，/api/folders 沒有回應。

- **錯誤訊息**：沒有錯誤訊息；瀏覽器網路面板中 `GET /api/folders` 一直沒有回應（curl 8 秒逾時，`000`）。
- **重現步驟**：在 macOS 由尚未取得「文件／下載項目」權限的程式啟動網頁伺服器 → 批次排程 →「加入課程」→ 資料夾清單空白、沒有讀取中提示。
- **影響範圍**：加入課程精靈第一步；只在 macOS 隱私權詢問尚未回答時發生（第一次使用、換電腦、或從新的程式啟動伺服器時）。

## 2. 根本原因

起始畫面為了顯示 PDF 數量，會列出 ~/Desktop、~/Documents、~/Downloads 的內容；macOS 在程式第一次列出這些資料夾時會先詢問使用者，詢問沒回答前呼叫就停住。網頁端也沒有讀取中狀態與逾時。

## 3. 修正或規避方式

起始畫面的三個家目錄捷徑不再列內容（pdf_count 為 null，使用者點進去才讀）；網頁 browseFolder 先顯示「讀取中…」，15 秒沒回應就中止並說明可能是 macOS 正在詢問權限。（相關程式碼註解加 `Refs: ISSUE-079`）

## 4. 防回歸

- `tests/test_folder_browser_start_screen.py::StartScreenTest::test_home_shortcuts_are_not_listed`
- `tests/test_folder_browser_start_screen.py::StartScreenTest::test_page_shows_loading_and_gives_up_after_a_timeout`

原紀錄（2026-12-23 前）：tests/test_folder_browser_start_screen.py（起始畫面不開啟家目錄捷徑、點進去仍計數、網頁有讀取中與逾時）；隔離環境實測起始畫面 13 ms 回應、逾時訊息正確。

## 相關文件

- [SPEC-030](../specs/030-strict-csp-maintainability-and-ux-walkthrough.md)
