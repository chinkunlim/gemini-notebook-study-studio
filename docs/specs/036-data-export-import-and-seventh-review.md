# SPEC-036：完整資料匯出／匯入，與第七輪審查修正

- **狀態**：Implemented <!-- Draft | Approved | Implemented | Deprecated -->
- **日期**：2026-12-02
- **相關任務 / ADR**：2026-12-02 第七輪審查（使用者：「全部修復，整個專案要有 import 和 export 功能。我要測試從舊的 notebooklm-batch-studio 把所有資料 export 出來，然後 import 到新的專案裡」）／ADR-026／ISSUE-098、ISSUE-099

## 1. 目標

1. 從任何一個安裝（例如私人的 notebooklm-batch-studio）把**全部學習資料**匯出成一個檔案，再匯入另一個安裝（例如公開版 gemini-notebook-study-studio 的新 clone），課程、講次、產出、測驗、複習、筆記、文獻、偏好都完整搬過去，路徑自動改到新位置。
2. 修正第七輪審查的全部發現。

## 2. 使用情境

- 換電腦或改用公開版：舊安裝匯出 → 新安裝（全新、還沒有課程）匯入 → 打開網頁一切照舊。
- 匯入前先預覽：看到檔案大小、課程數、版本，確認後才寫入。

## 3. 需求

- **必須 (Must)**：
  - **R1 匯出**：`studio-export-<時間>.tar.gz`，含 `manifest.json`（格式版本、程式版本、資料庫遷移版本、來源 DATA_DIR、建立時間、各區段檔案數與位元組、每個檔案 SHA-256）、`db/app.db`（SQLite backup API）、`data/` 下的 study、scratch、fonts、output、input、needs_review、state（不含瀏覽器登入設定檔）。可選：`deleted/`、`logs/`、登入資料（`NOTEBOOKLM_HOME` 與瀏覽器設定檔，含 Google session，會警告）。不寫入 iCloud；權限 600。
  - **R2 預覽**：讀 manifest，回報大小、課程數、版本相容性（壓縮檔的遷移版本比這個程式新時拒絕）、目標是否為空。
  - **R3 匯入**：只匯入到沒有課程的安裝（全新安裝）；先備份目標資料庫；逐檔驗證 SHA-256；解開資料；用 backup API 放入資料庫；`alembic upgrade head`；把所有文字欄位與 `state/*.json` 中的舊 DATA_DIR 前綴改成新 DATA_DIR；檢查完整性與產出檔是否存在，回報結果。
  - **R4 三個入口＋網頁**：CLI `data-export`／`data-import`；HTTP `POST /api/data/export`、`GET /api/data/import/preview`、`POST /api/data/import`（confirm）；MCP `export_all_data`、`preview_data_import`、`import_all_data`（confirm）；網頁「學習紀錄 → 資料照護」有匯出與匯入，用資料夾／檔案挑選器。
  - **R5 公開版資料夾分開**：公開版預設 `DATA_DIR=../../projects-data/gemini-notebook-study-studio`、`NOTEBOOKLM_HOME=~/.config/gemini-notebook-study-studio`，不會和舊專案用到同一個資料夾。
  - **R6 公開版說明正確**：README 標題、clone 指令用公開名稱；沒有指向未公開檔案的連結；說明 `.agents/` 是開發框架。
  - **R7 無障礙**：所有可見輸入欄位都有標籤。
  - **R8 載入**：pdf.js 在打開講義時才載入；合併後的 script 經最小化（保留原始檔）。
  - **R9 資料完整性**：SQLite 開啟外鍵檢查。
  - **R10 使用統計**：分頁關閉（pagehide）時也送出；有測試。
  - **R11 測試**：WebKit（Safari 核心）跑研讀流程與手機頁面（沒有 WebKit 時跳過）；網頁純函式補單元測試。
  - **R12 背景工作**：可選的開機自動啟動（macOS LaunchAgent），`scripts/autostart.sh install|uninstall|status`。
  - **R13 安全與相依**：`SECURITY.md`；公開 repo 開啟 Dependabot 警示與自動安全修補、main 禁止強制推送與刪除；評估 cryptography 51、pypdf 7、watchdog 7。
- **不做 (Out of scope)**：合併兩個都有課程的安裝；雲端同步。

## 4. 介面 / API

- `uv run notebooklm-batch-studio data-export --to <資料夾> [--with-deleted] [--with-logs] [--with-sign-in]`
- `uv run notebooklm-batch-studio data-import --from <檔案> [--yes]`

## 5. 驗收標準

- [x] **S1** Given 有課程、產出、測驗、偏好與 state 的安裝 A，When 匯出再匯入到全新安裝 B（不同 DATA_DIR），Then B 的課程、講次、產出、測驗、複習、偏好數量與 A 相同，所有路徑指向 B，產出檔都存在。
- [x] **S2** Given 壓縮檔有一個檔案被改動，When 匯入，Then 拒絕並說明哪個檔案不符。
- [x] **S3** Given 目標已有課程，When 匯入，Then 拒絕且不改任何資料。
- [x] **S4** Given 預設匯出，Then 不含瀏覽器登入設定檔、deleted、logs；加選項才包含。
- [x] **S5** Given HTTP 與 MCP，Then 匯入沒有 confirm 時不執行；預覽回報課程數與相容性。
- [x] **S6** Given 公開版副本，Then 預設 DATA_DIR 與登入資料夾使用 gemini-notebook-study-studio，README 名稱正確、沒有壞連結。
- [x] **S7** Given 所有頁面，Then 可見輸入欄位都有標籤。
- [x] **S8** Given 首頁，Then 沒打開講義前不載入 pdf.js；bundle 經最小化且頁面運作正常。
- [x] **S9** Given 刪除課程，Then 外鍵開啟下沒有孤兒資料且流程正常。
- [x] **S10** Given 分頁關閉，Then 待送的使用次數會送出。
- [x] **S11** Given WebKit，Then 研讀流程與手機頁面沒有錯誤。
- [x] **S12** Given autostart 腳本，Then 產生的 LaunchAgent 只綁 127.0.0.1、指向專案的啟動指令。

## 6. 未決問題

- 無。
