# SPEC-034：第五輪審查的全部修正（測試不碰真實帳號與網路、CI 權限、依版本更新、裝置期限、回復演練、手機捲動提示）

- **狀態**：Implemented <!-- Draft | Approved | Implemented | Deprecated -->
- **日期**：2026-12-02
- **相關任務 / ADR**：2026-12-02 第五輪審查（使用者：「全部修復」）／SPEC-033、ADR-023、ADR-024／ISSUE-094、ISSUE-095

## 1. 目標

第五輪 7 項發現全部修正。最嚴重的是測試會用真實登入資料：79 個測試檔有 55 個的設定指向 `~/.config/gemini-notebook-study-studio`，加入課程預覽的測試實際嘗試連線 Google 12 次（斷網實測）。

## 2. 使用情境

- 開發者或 Agent 在使用者的 Mac 上跑測試：不能用到真實帳號、額度或雲端資料，也不能讀寫真實 DATA_DIR。
- 使用者執行 `scripts/update.sh`：拿到已驗收的版本，不是開發中的 main。
- 弄丟的手機一直沒撤銷：登入狀態自己會過期。

## 3. 需求

- **必須 (Must)**：
  - **R1 測試隔離**：測試一律以 `tests` 套件載入（`unittest discover -s tests -t .`），`tests/__init__.py` 在任何測試前：把 `DATA_DIR`、`NOTEBOOKLM_HOME` 指向暫存資料夾、不讀專案 `.env`、擋掉非 127.0.0.1／::1 的連線（`NBS_ALLOW_NETWORK=1` 可暫時放行）。`AppConfig` 的 `data_dir`、`notebooklm_home` 預設值改為建立時讀環境變數，正式環境行為不變（`load_config` 仍明確傳入）。
  - **R2 防回歸**：測試檢查守衛已啟用、沒有任何測試設定寫死真實登入資料夾。
  - **R3 CI 權限與供應鏈**：workflow 設 `permissions: contents: read`；所有 Actions 鎖定 commit SHA（註解保留版本），Dependabot 繼續更新。
  - **R4 依版本更新**：`scripts/update.sh` 預設更新到最新的版本標籤（`--main` 才拿 main 最新）；`agentctl finish --tag` 之後可用 `scripts/release_tag.py notes vX.Y.Z` 從 CHANGELOG 產生該版說明，推送 tag 後建立 GitHub Release（經使用者同意才推送）。
  - **R5 裝置期限**：伺服器端裝置 session 30 天沒使用就失效；撤銷或失效超過 90 天的紀錄由每週資料庫檢查清除。
  - **R6 回復演練**（演練找到 ISSUE-095：複製檔案的還原會被 WAL 蓋回，改用 `db-restore`）：README 寫「更新出問題時回到前一版」的步驟（回到上一個 tag ＋ 用更新前備份）；`scripts/rollback_drill.py` 在暫存資料夾演練「備份 → 升級 → 用備份回復」並由測試執行。
  - **R7 手機捲動提示**：手機底部列可以捲動時，在有更多按鈕的那一邊顯示漸層。
- **不做 (Out of scope)**：Alembic 降級腳本（回復一律用更新前備份）。

## 4. 介面 / API

- 環境變數：`NBS_ALLOW_NETWORK`（只在測試有意義）。
- CLI：`scripts/update.sh [--main]`、`scripts/release_tag.py latest|notes vX.Y.Z`、`scripts/rollback_drill.py`。

## 5. 驗收標準

- [x] **S1** Given 任一測試，When 連線到非本機位址，Then 拋出錯誤且訊息說明測試禁止連外。
- [x] **S2** Given 測試中的 `AppConfig()`，Then `notebooklm_home`、`data_dir` 不是使用者真實路徑；測試檔沒有寫死真實登入資料夾。
- [x] **S3** Given CI workflow，Then 有 `permissions: contents: read`，每個 `uses:` 都鎖 40 位 SHA。
- [x] **S4** Given 有多個版本標籤，When `update.sh` 決定目標，Then 取最新標籤；`--main` 取 main。
- [x] **S5** Given 裝置 31 天沒使用，Then 該 session 回 401；撤銷 91 天的紀錄被清除。
- [x] **S6** Given 回復演練，Then 升級後用備份回復，資料與升級前相同。
- [x] **S7** Given 375px 且底部列右邊還有按鈕，Then 底部列有 `can-scroll-end` 提示；捲到最右後提示移到左邊。

## 6. 未決問題

- 無。

## 相關文件

- [SPEC-039](039-remote-login-page.md)
