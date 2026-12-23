# ISSUE-099：首頁一律載入 1.7 MB 的 pdf.js；21 個輸入欄位沒有標籤

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-02
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

第一次打開任何頁面就下載 pdf.js 與 worker（首次 3.1 MB）；筆記生成、文獻、問答等 21 個欄位螢幕閱讀器讀不出名稱。

- **錯誤訊息**：首次載入 63 個請求、3,115 KB；/static/vendor/pdfjs/pdf.worker.min.mjs 1,344 KB
- **重現步驟**：打開首頁（有課程時），看 Network
- **影響範圍**：手機透過 Tailscale 第一次開啟很慢；螢幕閱讀器使用者無法辨認欄位

## 2. 根本原因

studio-reader.js 在模組頂端靜態 import pdf.js，且雙欄版面選講次時（包括開機恢復上次的講次）就開 PDF，即使研讀工作室沒顯示；欄位旁的文字標籤沒有用 for 綁定。

## 3. 修正或規避方式

pdf.js 改成第一次開 PDF 才 import，閱讀器等研讀工作室顯示才載入（首次 1.4 MB）；所有欄位加 aria-label；bundle 以 rjsmin 最小化（gzip 181→146 KB）。（相關程式碼註解加 `Refs: ISSUE-099`）

## 4. 防回歸

- `tests/e2e/test_study_flow_e2e.py::StudyFlowE2ETest::test_pdfjs_loads_only_when_the_reader_opens`
- `tests/e2e/test_study_flow_e2e.py::StudyFlowE2ETest::test_every_visible_input_has_a_label`

原紀錄（2026-12-23 前）：tests/e2e/test_study_flow_e2e.py（首頁不載入 pdf.js、bundle 已最小化、所有可見欄位有標籤）

## 相關文件

- [SPEC-036](../specs/036-data-export-import-and-seventh-review.md)
