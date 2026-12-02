# ISSUE-086：全域型別檢查找到 4 個真的 JS 錯誤（字型選單壞掉等）

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-02
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

studio-fonts.js 呼叫已刪除的 chooseFont（字型下拉選單從 19b2704 起失效）；viewCourseDetail、selectTool、currentVisiblePdfPage 參數或回傳錯誤。

- **錯誤訊息**：`TS2304: Cannot find name 'chooseFont'` 等 4 項
- **重現步驟**：`uv run python scripts/js_global_check.py`（修正前）；網頁設定 → 字型下拉選單沒有反應
- **影響範圍**：字型選擇、課程詳情、閱讀器筆記工具、PDF 目前頁碼

## 2. 根本原因

tsc 只檢查各檔自己，跨檔的全域名稱沒有檢查；拆檔時漏搬函式。

## 3. 修正或規避方式

補回函式與修正呼叫；新增 jsconfig.all.json 與 scripts/js_global_check.py（TS2304/2552/2307/2554/2555 視為錯誤）。（相關程式碼註解加 `Refs: ISSUE-086`）

## 4. 防回歸

tests/test_frontend_types.py
