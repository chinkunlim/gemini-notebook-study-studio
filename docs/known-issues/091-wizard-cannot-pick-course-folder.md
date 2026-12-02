# ISSUE-091：加入課程精靈選不到標準結構的課程資料夾

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-02
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

study/<學期>/<課程>/02 Handouts/ 放講義的課程資料夾顯示 0 個 PDF，沒有「選」按鈕，「選這個資料夾」也不能按。

- **錯誤訊息**：資料夾清單顯示「BIO101 細胞生物學」沒有 PDF 數量也沒有「選」
- **重現步驟**：study/115-1/<課程>/02 Handouts/ 放兩份 PDF，開「加入課程」精靈瀏覽到 115-1
- **影響範圍**：使用標準學習資料夾結構的所有使用者都無法用精靈加入課程

## 2. 根本原因

folder_browser 只數資料夾第一層的 PDF，沒有用 course_parser 的講次判斷（02 Handouts 或課本章節）。

## 3. 修正或規避方式

改用 course_parser.count_lecture_pdfs，數法與加入課程時一致。（相關程式碼註解加 `Refs: ISSUE-091`）

## 4. 防回歸

tests/test_folder_browser_data_roots.py CourseLayoutCountTest；tests/e2e/test_workflows_e2e.py 走完精靈
