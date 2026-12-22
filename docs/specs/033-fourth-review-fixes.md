# SPEC-033：第四輪審查的全部修正（CI 判讀、相依更新、發版流程、日期、測試缺口、還原、遠端裝置、技術債、載入、功能檢討）

- **狀態**：Implemented <!-- Draft | Approved | Implemented | Deprecated -->
- **日期**：2026-12-02
- **相關任務 / ADR**：2026-12-02 第四輪審查（使用者：「全部修復，修復後，再進行測試」）／SPEC-031、SPEC-032、ADR-022、ADR-023／ISSUE-088～093

## 1. 目標

第四輪 13 項發現全部修正：CI 狀態腳本會把其他分支當成 main、Dependabot 每週失敗並提大版本、發版條件被刻意暫停的任務永遠卡住、考試倒數在台灣凌晨多算一天、文獻模組與主要流程缺測試、還原流程沒走過、遠端只有一把共用 token、技術債沒有上限、首頁 61 個 script、功能沒有檢討時程、iOS 離線條件沒寫。

## 2. 使用情境

- Agent 推送後執行 `ci_status.py --wait`，要看到的是自己推送的那個分支與 commit。
- 使用者在考試當天早上 7 點打開研讀總覽。
- 使用者換新電腦或硬碟壞掉，要從加密備份把資料接回來。
- 使用者從手機與平板（Tailscale）連線，弄丟手機時只撤銷那一台。

## 3. 需求

- **必須 (Must)**：
  - **R1 CI 狀態**：`scripts/ci_status.py` 只看目前分支（可用 `--branch` 指定）；等的是 HEAD commit 的每個 workflow。
  - **R2 Dependabot**：忽略 `notebooklm-py` 鎖住的 httpx 範圍（≥0.29）與所有 semver-major 更新（大版本另外手動評估）；週更新合併成少量 PR。
  - **R3 CI 觸發**：`push` 只在 main，PR 用 `pull_request`，同一個 commit 不再跑兩次。
  - **R4 發版流程**：任務卡新增 `deferred`（使用者決定暫停）與 `waiting_user`（等使用者實機驗收）兩種狀態與指令；`finish --tag` 對 patch 發版只擋 open／in_progress／handed_off，minor／major 另擋 `waiting_user`。TASK-041 → deferred；TASK-036、TASK-040 → waiting_user；發 v0.1.1。
  - **R5 考試倒數**：倒數、今日到期等「日期」一律用本機日期，不用 UTC 日期。
  - **R6 文獻測試**：`literature/notebook_service.py`、`literature/manager.py`、`http/literature.py`、`gemini/model_controls.py` 各達 60% 以上；`scripts/coverage_floors.py` 依 `pyproject.toml` 的 `[tool.coverage_floors]` 擋個別模組。
  - **R7 e2e**：瀏覽器測試新增「加入課程精靈」「文獻收集頁」「筆記生成頁」「佇列執行並看到產出」。
  - **R8 還原**：`backup-restore` 還原後印出接回步驟並驗證資料庫可開啟；`backup-export --with-notes` 一併加密 `03 Notes` 的產出筆記（不含講義 PDF 原檔）；README 寫完整還原步驟；測試走完匯出→還原→用還原的資料庫開 app。
  - **R9 遠端裝置**：每台裝置第一次用 `?token=` 登入時產生自己的裝置 session（cookie 只放隨機 session id，不放 token），資料庫記裝置名稱與最後使用時間；設定頁與 HTTP／MCP 可列出、撤銷；錯誤 token 每個來源 10 分鐘 10 次後回 429。
  - **R10 技術債上限**：mixin 數量、services 層 `except Exception` 數量、JS 型別提示數量只能減少（測試以目前數字為上限）；services 層吞掉例外但沒記 log 的改掉；資料庫 engine 每個網址只建一次。
  - **R11 載入**：首頁的一般 script 由伺服器合併成一個帶版本的 `/static/bundle.js`（不建置、仍是同樣的原始檔），請求數從 61 降到個位數。
  - **R12 功能檢討**：`scripts/usage_review.py` 列出指定天數內 0 次使用的頁面、工作台項目與動作；首次檢討日期寫進 TASK-036／PROJECT_RULES。
  - **R13 行動裝置**：README 寫明 iOS 離線需要 https（`tailscale serve`）；隔離環境用 375px 走一輪主要頁面並記錄；實機項目加進 TASK-036 §5。
- **不做 (Out of scope)**：把 29 個 mixin 全部改寫（只設上限、新增不得再用）；改用打包工具。

## 4. 介面 / API

- `GET /api/remote-devices`、`DELETE /api/remote-devices/{id}`（confirm）；MCP `list_remote_devices`、`revoke_remote_device(confirm)`。
- `GET /static/bundle.js?v=<hash>`。
- CLI：`backup-export --with-notes`；`agentctl task defer|wait-user TASK-NNN --reason ...`。

## 5. 驗收標準

- [x] **S1** Given 其他分支有較新的 run，When `ci_status.py` 在 main 執行，Then 只回報 main 的 HEAD。
- [x] **S2** Given `.github/dependabot.yml`，Then 忽略 semver-major 與 httpx ≥0.29；CI 的 push 只在 main。
- [x] **S3** Given 只剩 deferred 與 waiting_user 任務，When `finish` 檢查 patch 發版，Then 任務項目通過；minor 發版仍不通過。
- [x] **S4** Given 台灣時間考試當天 07:00，Then 倒數為 0。
- [x] **S5** Given 文獻四個模組，Then 覆蓋率各 ≥ 60%，`coverage_floors.py` 通過。
- [x] **S6** Given 隔離資料，When 瀏覽器走加入課程、文獻、筆記生成、佇列執行，Then 每頁都出現預期內容且 CSP 違規 0。
- [x] **S7** Given 匯出（含筆記）再還原到空資料夾，Then 還原的資料庫可開啟、筆記檔內容相同。
- [x] **S8** Given 一台裝置用 token 登入，Then cookie 不含 token；撤銷後該裝置 401；另一台不受影響。
- [x] **S9** Given 連續 11 次錯誤 token，Then 第 11 次回 429。
- [x] **S10** Given 技術債上限測試，Then 數字不超過記錄值；同一網址只建一個 engine。
- [x] **S11** Given 首頁，Then 一般 script 請求 ≤ 5，bundle 帶版本且可快取。
- [x] **S12** Given 使用統計，When `usage_review.py --days 28`，Then 列出 0 次使用的項目。

## 6. 未決問題

- 無。

## 相關文件

- [ISSUE-095](../known-issues/095-restore-by-file-copy-undone-by-wal.md)
- [SPEC-034](034-fifth-review-fixes.md)
- [SPEC-039](039-remote-login-page.md)
