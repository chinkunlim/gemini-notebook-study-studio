# 術語對照表（GLOSSARY）

> SPEC-031 R27。畫面、文件、程式碼用的名稱不完全一樣，這裡統一對照。新增術語時照字母／筆畫順序補一列。

## 產品與外部服務

| 畫面／文件上的名稱 | 程式碼裡的名稱 | 說明 |
|---|---|---|
| Gemini Notebook | `notebooklm`（套件 notebooklm-py、`adapters/notebooklm/`、`NOTEBOOKLM_HOME`） | Google 在 2026-07-16 把 NotebookLM 改名為 Gemini Notebook（`notebook.google.com`）。只改顯示名稱，程式識別名稱沿用 `notebooklm`（ADR-006）。 |
| Gemini（網頁版） | `adapters/gemini/`、`gemini_*` | 筆記生成用的 Gemini 對話網頁，與 Gemini Notebook 是不同服務、不同登入。 |
| Studio | `artifacts`、`list_studio_rows` | Gemini Notebook 右側產生音檔、報告、學習網頁等的區塊。 |
| 學習工作室 | 專案 `notebooklm-batch-studio` | 本程式的產品名稱「Gemini Notebook 學習工作室」。 |
| Open WebUI | `/openapi-study.json` | 本機 AI 聊天介面；精簡版 API 只給它學習查詢類工具（SPEC-031 R12）。 |

## 學習資料

| 畫面上的名稱 | 程式碼裡的名稱 | 說明 |
|---|---|---|
| 課程 | `Course`、`course_code`（例：`115-1_CP91000`） | 學期＋課號＝課程身分（ADR-014）。 |
| 講次 | `Lecture`、`lecture_no` | 一份講義 PDF 或一個課本章節。 |
| 產出 | `artifact`、`ArtifactJob`、`artifact_type` | 音檔、測驗、學習卡、心智圖、報告、資訊圖表、簡報、表格、影片、學習網頁。 |
| 產出模式 | `profile`（`full`、`record-only`…） | 決定要不要排程生成；record-only 只登錄不生成。 |
| 批次排程／佇列 | `queue`、`WorkerPool` | 依序生成產出，額度用完進入 `quota_wait`。 |
| 等待額度 | `JobStatus.QUOTA_WAIT` | 額度窗重置後自動繼續。 |
| 需審查 | `JobStatus.NEEDS_REVIEW`、`DATA_DIR/needs_review/` | 品質不足（例如測驗不到 30 題）。 |
| 弱點複習／錯題 | `quiz_mistakes` | 測驗答錯的題目。 |
| 學習卡複習 | `review_items`（Leitner `stage`） | 間隔重複（ADR-003）。 |
| 學習循環 | `study_progress`、`study/plan` | 研讀總覽上每講的步驟。 |
| 問答筆記 | `course_qa_notes`、`QA_Notes/` | ⌘J 提問整理後的筆記（ADR-010）。 |
| 學習指標 | `/api/insights`、`learning_insights.py` | 每週研讀講數、第二次測驗進步、連續學習天數（SPEC-031 R21）。 |
| 功能使用統計 | `feature_usage`、`/api/usage` | 只存在本機的動作名稱與次數（SPEC-031 R22）。 |
| 進階工具 | 偏好 `advanced.hidden` | 使用者自己收起的少用功能（SPEC-031 R29）。 |

## 資料夾

| 名稱 | 位置 | 說明 |
|---|---|---|
| 學習資料庫 | `DATA_DIR/study/<學期>/<CODE__NUM-課名>/` | 五個分類 `01 Materials`…`05 Assignments`。 |
| 未歸檔暫存 | `DATA_DIR/scratch/<種類>/` | 還沒放進課程的檔案；匯出檔在 `scratch/outputs/`。 |
| 回收區 | `DATA_DIR/deleted/` | 刪除前的暫存；超過 90 天的項目經使用者確認才永久刪除（SPEC-031 R23）。 |
| 備份 | `DATA_DIR/backups/db-*` | `update.sh` 與每週資料庫檢查產生的資料庫備份。 |

## 工程

| 名稱 | 說明 |
|---|---|
| `data-on-*` | 網頁事件寫法，取代 `onclick=`（ADR-019）。 |
| `data-style` | 網頁樣式寫法，取代 `style=`（SPEC-031 R18、ADR-021）。 |
| 三個入口 | HTTP、MCP、網頁同時提供同一個功能（核心規則 13）。 |
| 隔離環境 | 暫存資料夾＋資料庫複本＋8770 埠，實測時不碰真實資料（PROJECT_RULES）。 |
| 背景排程器 | `BackgroundScheduler`，所有週期工作共用一個執行緒（SPEC-031 R25）。 |
