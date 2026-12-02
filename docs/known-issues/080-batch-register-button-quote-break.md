# ISSUE-080：「登錄本學期所有未登錄課程」按鈕在課號含單引號時失效

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-01
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

學習紀錄頁批次登錄按鈕把 JSON.stringify(課號陣列) 直接放進單引號 onclick 屬性，沒有跳脫。

- **錯誤訊息**：按鈕沒有反應；主控台可能出現 `SyntaxError`（屬性被單引號提早截斷）。
- **重現步驟**：study/<學期>/ 下放一個名稱含 `'` 的未登錄課程資料夾 → 學習紀錄 →「登錄本學期所有未登錄課程」。
- **影響範圍**：學習紀錄頁的批次登錄按鈕；SPEC-030 前就存在，2026-12-01 改寫 inline 事件時發現。

## 2. 根本原因

onclick='registerLibraryCourses(${JSON.stringify(pending)}, true)' 只靠屬性引號包住；課號或資料夾名含 ' 時屬性提早結束，按鈕失效，也可能讓資料變成程式碼。

## 3. 修正或規避方式

改為 data-on-click="registerLibraryCourses(${escHtml(JSON.stringify(pending))}, true)"，由 studio-actions.js 以受限文法解析（ADR-019）。（相關程式碼註解加 `Refs: ISSUE-080`）

## 4. 防回歸

tests/test_strict_csp.py（不允許 inline 事件、解析器把含引號的字串當資料）；瀏覽器實測課號 C'1 可正確傳入。
