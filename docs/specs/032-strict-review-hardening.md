# SPEC-032：嚴格審查的全部修正（安全、穩定、效能、行動、資料、產品流程）

- **狀態**：Implemented <!-- Draft | Approved | Implemented | Deprecated -->
- **日期**：2026-12-02
- **相關任務 / ADR**：2026-12-02 第三輪嚴格審查（使用者：「全部建議都要修復」）／ADR-013、ADR-019、ADR-021、ADR-022／ISSUE-083～087

## 1. 目標

第三輪從 11 個角度找到的問題全部修正，包括實測證實的跨站請求偽造（23 個無內容 POST 可被任何網站觸發）、上一輪自己造成的 422→500 錯誤、遠端 token 進入存取紀錄、檢查指令直接遷移真實資料庫。

## 2. 使用情境

- 使用者開著學習工作室同時瀏覽其他網站；用 iPhone 經 Tailscale 連線；Claude Code／Antigravity 透過 MCP 操作；開發者推送後由 CI 把關。

## 3. 需求

### 安全與錯誤（P0）
- **R1 CSRF**：所有會改變狀態的請求（POST／PUT／PATCH／DELETE）若帶 `Origin` 或 `Sec-Fetch-Site`，必須是同站或 `HTTP_ALLOWED_ORIGINS` 內；跨站一律 403。沒有這兩個標頭的非瀏覽器用戶端（curl、Open WebUI 伺服器端、測試）照舊。
- **R2 422 不再變 500**：驗證錯誤用 `jsonable_encoder` 輸出（bytes 等型別不再讓處理器出錯）。
- **R3 紀錄不含 token**：uvicorn 存取紀錄與應用程式 log 中的 `token=…` 一律遮蔽成 `token=***`。
- **R4 檢查不碰真實資料庫**：`agentctl check` 的資料庫遷移檢查改在暫存資料庫上從頭跑（`scripts/db_migration_check.py`）；真實資料庫只由 `update.sh`（先備份）升級。
- **R5 請求大小上限**：JSON 請求 2 MB、上傳 100 MB，超過回 413。

### 後端一致性（P1）
- **R6 冪等鍵綁定內容**：鍵與方法、路徑、請求內容雜湊綁定；同鍵不同內容回 422；只快取 1 MB 以下的非串流回應；存在資料庫（`idempotency_keys`，10 分鐘），重啟與多程序共用。
- **R7 明確的例外類型**：`domain/exceptions.py` 加 `NotFoundError`、`ConflictError`、`InvalidInputError`（皆相容 `ValueError`）；全域處理器依型別回 404／409／400；移除以錯誤訊息字串判斷狀態碼的寫法。
- **R8 錯誤訊息中文**：使用者會看到的錯誤（HTTP `detail`、service 拋出的訊息）一律中文。

### 測試（P1）
- **R9 有資料的端到端測試**：e2e 以假資料建立課程（講義 PDF、測驗、學習卡、心智圖），走過選課 → 研讀工作室 → 閱讀器 → 測驗交卷 → 弱點複習；等待改為等特定狀態（不用固定毫秒）。
- **R10 安全測試**：CSRF、格式錯誤請求、超大請求、token 遮蔽、冪等鍵衝突都有測試。
- **R11 覆蓋率**：新 MCP 工具測滿；CI 設覆蓋率門檻（不可低於基準）。

### 前端與行動（P2）
- **R12 載入效能**：靜態檔網址帶內容雜湊版本 `?v=`，帶版本的回應可長期快取（immutable），不帶版本的照舊重新確認；開啟 GZip；首次載入後再次開啟不再重新下載腳本。
- **R13 型別**：所有網頁腳本都納入型別檢查（`globals.d.ts` 由腳本自動產生）；API 型別由 OpenAPI 自動產生。
- **R14 觸控區**：觸控裝置上所有可點元素至少 44×44 px。
- **R15 對比**：e2e 檢查主要文字、次要文字、按鈕、標籤在深淺主題都 ≥ 4.5:1。
- **R16 狀態不只靠顏色**：工作狀態、講次紅黃綠等同時有文字或符號。
- **R17 進階工具**：收起功能也涵蓋工具卡（`data-tool`）與其他入口。
- **R18 離線快取上限**：一般快取最多 300 項、檔案（PDF、圖片）最多 40 項，舊的先刪；「設計與自訂」可清除離線資料；遠端 token 失效時自動清除。
- **R19 token cookie**：只在 https 連線時加 `Secure`，http 的 Tailscale 也能用；說明文件寫清楚。

### 架構（P2）
- **R20 MCP 精簡工具集**：`notebooklm-batch-studio mcp --toolset study` 只提供學習查詢與常用動作（約 20 個）。
- **R21 單一組裝**：HTTP 與 MCP 共用一個服務組裝函式；新功能用組合。

### 資料（P2）
- **R22 時間一律 UTC**：資料庫時間欄位讀出時一律帶 UTC 時區。
- **R23 備份保留**：每週備份只留最近 8 份，較舊的移到 `deleted/backups/`（照既有規則，不直接刪除）。
- **R24 異地備份**：`backup-export --to <資料夾>` 產生加密（密碼）備份檔，含資料庫與設定；不寫入 iCloud（使用者規則），由使用者選資料夾。
- **R25 磁碟用量**：資料照護卡片顯示 study／deleted／state／backups／logs 用量。

### 產品與流程（P2）
- **R26 指標目標**：每週研讀講數、第二次測驗進步可設目標（預設 5 講、+15 分），卡片顯示達成度。
- **R27 功能盤點**：`docs/product/FEATURE_INVENTORY.md` 列出所有功能、入口、使用量來源與去留判斷規則；功能數量變化寫進每次發版。
- **R28 舊規格追蹤**：所有規格的驗收項目都加編號；SPEC-001～029 每份至少有一個測試引用（規格層級），SPEC-030 起維持逐項。
- **R29 規格狀態**：SPEC-024／025／026 狀態與實際一致。
- **R30 發版**：目前內容發成 v0.1.1（git tag）；v0.2 仍等 TASK-036 #12、#13、#15。
- **R31 CI**：快取 Playwright 瀏覽器；Dependabot（pip/uv、GitHub Actions、npm）。

## 4. 驗收標準（Given / When / Then）

- [x] **S1** Given 跨站 `Origin`，When POST 任一端點，Then 403 且動作沒有執行；同站與無 Origin 照常。
- [x] **S2** Given `text/plain` 送 JSON 端點，Then 422（不是 500）。
- [x] **S3** Given 存取紀錄含 `?token=abc`，Then 寫出的紀錄是 `token=***`。
- [x] **S4** Given `agentctl check`，Then 真實資料庫的 alembic 版本與修改時間不變。
- [x] **S5** Given 超過上限的請求，Then 413。
- [x] **S6** Given 同一冪等鍵不同內容，Then 422；相同內容在另一個 app 實例也回放。
- [x] **S7** Given service 拋出 NotFoundError／ConflictError／InvalidInputError，Then 404／409／400，且入口層沒有比對訊息字串。
- [x] **S8** Given 有課程的假資料，When e2e 走過研讀流程，Then 交卷成功、錯題出現在弱點複習、CSP 違規 0。
- [x] **S9** Given 帶版本的靜態檔，Then `Cache-Control: immutable` 且回應經 GZip。
- [x] **S10** Given 觸控裝置 375px，Then 可點元素都 ≥ 44px。
- [x] **S11** Given 深淺主題，Then 抽查的文字對比都 ≥ 4.5:1。
- [x] **S12** Given 離線快取超過上限，Then 最舊的被刪除；按「清除離線資料」後快取為空。
- [x] **S13** Given `mcp --toolset study`，Then 只註冊清單內的工具。
- [x] **S14** Given 讀出的時間欄位，Then 一律帶 UTC 時區。
- [x] **S15** Given 第 9 份每週備份，Then 最舊的一份移到 deleted/backups/。
- [x] **S16** Given `backup-export`，Then 產生的檔案需正確密碼才能還原。
- [x] **S17** Given 學習指標設了目標，Then 卡片與 API 顯示達成度。
- [x] **S18** Given spec_trace，Then 所有規格都有測試引用，SPEC-030 起逐項。

## 5. 未決問題

- 無。

## 相關文件

- [SPEC-033](033-fourth-review-fixes.md)
