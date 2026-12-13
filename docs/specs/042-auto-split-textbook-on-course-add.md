# SPEC-042 — 加入新課程時自動偵測並切割 `01 Materials` 整本課本

- **狀態**: `Implemented`
- **日期**: `2026-12-14`
- **來源**: 使用者回饋（加入只有 `01 Materials/` 整本電子書的新課程時，應自動完成切章再掃描排程；既有課程後期新放課本時才使用手動切割）

## 1. 問題與目標
目前 `add_course_folders` 僅掃描 `02 Handouts/` 與已標記 `.textbook.json` 的章節資料夾，若新課程資料夾內只有 `01 Materials/<book>.pdf`，匯入後會變成 `0 講`，使用者還得另外手動觸發「切割課本」與「重新掃描」才能排入上傳與生成。

目標：在「加入新課程」與「預覽」流程中，若尚未有任何講次且 `01 Materials/` 存在未切分課本，自動先依目錄切出各章節 PDF 再登錄講次與排程；既有的手動 `split_textbook`（HTTP / MCP / UI）保留給後期新加入的課本使用。

## 2. 驗收場景（Given / When / Then）

### S1：加入只有 `01 Materials/` 未切分課本的新課程時自動切章並排程
- **Given** 資料夾內沒有 `02 Handouts/*.pdf` 也沒有已標記 `.textbook.json` 的章節，但在 `01 Materials/` 有可依目錄切章的課本 PDF
- **When** 呼叫 `add_course_folders`（HTTP `POST /api/courses`、MCP 或精靈 UI「確認加入」）
- **Then** 系統自動先將該課本切分為各章 PDF 到 `01 Materials/<書名>/`（含 `.textbook.json`），再掃描並登錄為講次（`lecture_count > 0`），並依所選配置排入對應工作

### S2：預覽（`preview_course_folders`）不寫入磁碟但能反映待切章數
- **Given** 資料夾只有 `01 Materials/` 未切分課本，尚未加入課程
- **When** 呼叫 `preview_course_folders`（`POST /api/courses/preview`）
- **Then** 磁碟上不會預先建立章節檔案（read-only），但回傳的 `lecture_count` 與 `estimated_jobs` 會反映預計切出的章節數，並標註將自動切章

### S3：已有講義或無法切章的課本保持安全邊界
- **Given** 資料夾已有 `02 Handouts/` 講義、或已切分過的 `.textbook.json` 章節、或 `01 Materials/` PDF 無書籤目錄導致無法切章
- **When** 呼叫 `add_course_folders`
- **Then** 已有講義或已切分章節時不觸發自動切割（保留既有行為與後期手動 `split_textbook` 入口）；若無法切章則記錄警告並安全繼續完成課程登錄，不使整個加入流程失敗
