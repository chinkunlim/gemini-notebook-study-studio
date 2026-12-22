# ADR-026：完整資料匯出／匯入：單一檔案、SHA-256、只匯入新安裝、路徑前綴改寫

- **狀態**：Accepted <!-- Proposed | Accepted | Superseded by ADR-NNN -->
- **日期**：2026-12-02
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 背景與問題

使用者要能從舊的 notebooklm-batch-studio 把所有資料搬到新專案（公開版 clone）。資料庫存了 DATA_DIR 下的絕對路徑（courses.source_dir/study_dir、artifact_jobs.output_file/interactive_path、state/*.json），換位置後全部失效；state/ 有 180 MB 瀏覽器登入設定檔。

## 2. 評估過的方案

| 方案 | 優點 | 缺點 |
|---|---|---|
| A：直接複製 DATA_DIR 資料夾 | 不用寫程式 | 資料庫裡的絕對路徑全部失效；WAL 下複製檔案不可靠；會帶走登入資料 |
| B：匯出檔＋驗證＋路徑改寫（採用） | 可預覽、可驗證、換位置也能用 | 需要額外的匯出檔空間 |

## 3. 決策與理由

匯出：tar.gz（manifest＋每檔 SHA-256＋SQLite backup API 的資料庫＋DATA_DIR 主要資料夾；登入資料、deleted、logs 需選擇才包含）。匯入：只接受沒有課程的安裝；先全部解開並驗證雜湊才寫入；資料庫用 backup API 放入（舊的先備份）、alembic upgrade head、所有文字欄位與 state/*.json 的舊 DATA_DIR 前綴改成新的；最後完整性與產出檔存在檢查。HTTP／網頁只從 DATA_DIR/exports、下載項目、桌面的清單挑檔案，不接受任意路徑。公開版預設用自己的 DATA_DIR 與登入資料夾，避免和舊專案共用。

## 4. 影響與代價

搬家一個指令完成且可驗證；不支援合併兩個都有資料的安裝（刻意，避免衝突）。新增的路徑欄位只要以 DATA_DIR 開頭就會自動改寫；不在 DATA_DIR 下的外部路徑（例如 LEGACY_NOTE_STUDIO_DIR）不會改。檔案大小約等於 study＋scratch（目前約 640 MB）。

## 相關文件

- [SPEC-036](../specs/036-data-export-import-and-seventh-review.md)
