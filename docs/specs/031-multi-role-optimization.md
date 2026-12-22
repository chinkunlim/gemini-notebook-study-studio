# SPEC-031：多角色審查的優化（品質關卡、資料安全、介面狀態、離線與行動、學習指標）

- **狀態**：Implemented <!-- Draft | Approved | Implemented | Deprecated -->
- **日期**：2026-12-01
- **相關任務 / ADR**：2026-12-01 多角色審查（使用者：「全部修復，順序請你自行安排」）／ADR-008、ADR-009、ADR-013、ADR-019、ADR-020

## 1. 目標

把 2026-12-01 從 PM、SA、UX/UI、架構、前端、後端、全端、行動、資料、QA、DevOps/資安 11 個角度提出的 27 項建議全部落實。最急的是 GitHub 上 CI 與 Pages 一直失敗卻沒人發現。

## 2. 使用情境

- 使用者在 Mac、iPhone、iPad 研讀；網頁伺服器、MCP 伺服器與 watch 同時運作。
- Claude Code／Antigravity 改程式後推上 GitHub，CI 要能擋住壞掉的版本。
- Open WebUI 的本機模型要能選對工具查學習進度。

## 3. 需求（依處理順序）

### P0 讓錯誤看得到、資料庫不鎖死
- **R1 CI 綠燈**：CI 安裝 Playwright Chromium；需要真瀏覽器的測試在本機沒有瀏覽器時跳過而不是失敗。
- **R2 Pages**：`docs/.nojekyll`，GitHub Pages 不再經過 Jekyll（開發文件中的 `{{` 不再讓部署失敗）。
- **R3 CI 狀態看得到**：`scripts/ci_status.py` 顯示最近一次 CI 與 Pages 結果（`gh`，無網路時說明原因）；README 加 CI 徽章；推送後提醒查看。
- **R4 CI 測試指令加 `-b`**，與本機一致。
- **R5 SQLite**：每個連線設定 `journal_mode=WAL`、`busy_timeout=5000`，讓三個程序同時寫入時等待而不是立即失敗。（不開 `foreign_keys`：既有資料與刪除流程沒有在外鍵強制下驗證過，開了可能讓刪除失敗。）

### P1 品質關卡與後端一致性
- **R6 端到端測試**：Playwright 在隔離資料上啟動真實伺服器，走過 7 頁、工具卡、測驗交卷，並要求 CSP 違規 0、頁面錯誤 0；沒有 Chromium 時跳過。CI 會執行。
- **R7 覆蓋率**：`coverage` 測量並在 CI 輸出報表（先不設門檻，記錄基準值）。
- **R8 依賴漏洞掃描**：CI 執行 `pip-audit`。
- **R9 規格追蹤**：`scripts/spec_trace.py` 列出每份規格的驗收項目（`S1`、`R1`…）與標註 `SPEC-NNN Sx` 的測試；SPEC-030 起每個驗收項目至少要對到一個測試，測試會擋。
- **R10 統一錯誤格式**：所有 4xx/5xx 回應為 `{"detail", "code", "hint"}`（保留 `detail` 相容前端），未預期例外回 500 且不洩漏內部訊息。
- **R11 冪等鍵**：會花額度或建立資料的 POST 接受 `Idempotency-Key`，相同鍵 10 分鐘內回傳第一次的結果而不重做。
- **R12 給 Open WebUI 的精簡 API**：`/openapi-study.json` 只列學習查詢類（課程、進度、弱點、學習卡、到期複習、學習紀錄、搜尋問答筆記等）約 15 個操作；原本的 `/openapi.json` 不變。
- **R13 資料庫健康檢查**：網頁伺服器每 7 天自動執行 `PRAGMA integrity_check` 並做一次資料庫備份；結果記 log，失敗時發通知；CLI `db-check` 可手動執行。
- **R14 共用狀態元件**：`studio-states.js` 提供讀取中／逾時／錯誤／空白四種畫面（每種都有下一步按鈕或重試），以及有逾時的 `fetchJson`；主要清單（課程、佇列、學習紀錄、文獻、問答筆記）改用它。
- **R15 無障礙**：所有互動元素可用 Tab 到達且有可見焦點框；深淺主題文字對比 ≥ 4.5:1；端到端測試檢查焦點框與對比。

### P2 前端、行動、資料與指標
- **R16 前端模組化**：新增 `jsconfig.json`＋`pnpm` 的 TypeScript 只做型別檢查（`// @ts-check`，不產生檔案）；純函式抽成 ES module 並加型別檢查；之後新檔一律寫成 module（PROJECT_RULES）。
- **R17 JS 單元測試**：`node --test` 測純函式（動作解析、記憶強度、心智圖版面等），由 Python 測試呼叫（沒有 Node 時跳過）。
- **R18 inline style 移除**：273 個 `style=` 改成 class（靜態）或白名單屬性的 `data-style`（動態），主畫面 CSP 拿掉 `style-src 'unsafe-inline'`。
- **R19 離線**：service worker 快取網頁外殼與研讀資料（學習卡、測驗、講義 PDF、重點），網路優先、斷線時用快取；寫入動作不快取。
- **R20 遠端連線 token**：設定 `HTTP_API_TOKEN` 後，非本機連線（例如 Tailscale）必須帶 token（`Authorization: Bearer` 或用 `?token=` 換成 HttpOnly cookie）；本機連線不受影響。
- **R21 學習指標**：`GET /api/insights`（及 MCP、網頁卡片）：每週完成複習的講數、同一講第二次測驗的進步幅度、連續學習天數。
- **R22 本機功能使用統計**：記錄每個 `data-on-*` 動作與頁面切換的次數（只存在本機 SQLite，不含內容）；`GET /api/usage` 與 MCP 列出很少使用的功能。
- **R23 `deleted/` 保留政策**：列出超過 90 天的項目與大小；只有使用者確認（網頁按鈕、MCP `confirm=True`）才永久刪除。
- **R24 學習資料匯出**：測驗、錯題、複習、學習時間匯出成 CSV（zip），HTTP／MCP／網頁皆可。
- **R25 背景工作統一排程**：一個 `BackgroundScheduler` 註冊週期工作（資料夾同步、資料庫健康檢查、通知），取代各自的計時器；新功能用組合（服務物件）而非新增 mixin（PROJECT_RULES）。
- **R26 iOS 背景播放**：音檔播放器設定 Media Session（標題、播放／暫停／前後跳），鎖定畫面可控制。
- **R27 術語對照表**：`docs/architecture/GLOSSARY.md`。

### 流程
- **R28 發版門檻**：TASK-036 中與真實產出有關的使用者測試（#12、#13、#15）通過前不發 v0.2（`agentctl finish` 前要檢查，記在 PROJECT_RULES）。
- **R29 進階工具**：使用統計累積 30 天後，網頁提示「這些功能 30 天沒用過，要收進進階工具嗎？」，由使用者決定（不自動隱藏）。

- **不做**：不換前端框架、不加打包工具；不自動刪除任何資料。

## 4. 驗收標準（Given / When / Then）

- [x] **S1** Given 推到 GitHub，When CI 跑完，Then 綠燈；Pages 部署成功。
- [x] **S2** Given 兩個程序同時寫入，When 一方持有寫鎖，Then 另一方等待後成功（WAL、busy_timeout）。
- [x] **S3** Given 隔離伺服器，When 端到端測試走過主要頁面，Then CSP 違規 0、頁面錯誤 0、焦點框可見。
- [x] **S4** Given 任一 API 錯誤，When 回應，Then 有 `detail`、`code`、`hint`；500 不含堆疊。
- [x] **S5** Given 相同 `Idempotency-Key` 送兩次，Then 第二次回傳相同結果且服務只執行一次。
- [x] **S6** Given `/openapi-study.json`，Then 只含學習查詢類操作且都存在於完整 API。
- [x] **S7** Given 規格 SPEC-030 以後，When 執行 spec_trace，Then 每個驗收項目都有測試。
- [x] **S8** Given 主畫面，Then CSP 為 `script-src 'self'; style-src 'self'`（無 unsafe-inline），且頁面樣式與原本相同。
- [x] **S9** Given 設定 token 且非本機連線，When 沒帶 token，Then 401；帶 token 後可用；本機連線不需要。
- [x] **S10** Given 斷線，When 重新開啟研讀工作室，Then 已看過的學習卡、測驗可用。
- [x] **S11** Given 學習紀錄，Then insights、usage、匯出 CSV、deleted 保留預覽都有 HTTP、MCP、網頁入口，刪除需要確認。
- [x] **S12** Given 網頁伺服器運作 7 天，Then 執行一次資料庫健康檢查與備份（排程器測試以假時鐘驗證）。

## 5. 驗收紀錄（2026-12-02，Claude Code）

- **測試**：707 項 Python 測試（含 3 個 Playwright 端到端測試、Node 單元測試與 tsc 型別檢查的包裝）全數通過；`node --test` 11 項通過；`tsc -p jsconfig.json` 無錯誤；`scripts/spec_trace.py`：SPEC-030 9/9、SPEC-031 12/12；`coverage` 基準 84%（分支覆蓋，未設門檻）；`pip-audit` 0 個漏洞（修正 ISSUE-082）；`agentctl check` 通過，Code Review Guard 只剩「刪除註解」警告（原始碼只有 6 行刻意改寫，其餘是重新產生的 `docs/demo/index.html`）。
- **S1**：本機無法驗證 GitHub；修正內容（CI 安裝 Chromium、`docs/.nojekyll`）由 `tests/test_ci_status.py` 檢查，推送後以 `scripts/ci_status.py --wait` 確認（ISSUE-081）。
- **S2**：`tests/test_sqlite_concurrency.py`（WAL、busy_timeout、另一連線持有寫鎖時等待後成功）。
- **S3／S8／S10**：`tests/e2e/test_dashboard_e2e.py`：7 頁＋加入課程精靈 CSP 違規 0、頁面錯誤 0；Tab 有焦點框、深淺主題對比 ≥ 4.5；瀏覽一次後離線重新整理仍可開啟。過程中抓到並修正：自訂配色用 `<style>` 被新 CSP 擋住（改 constructed stylesheet）、第一次造訪的檔案沒進離線快取（安裝時預先快取）。
- **隔離環境實測**（真實資料庫與 study 複本、8770）：CSP `script-src 'self'; style-src 'self'`，236 個 `data-style` 全部套用，7 頁 CSP 違規 0、錯誤 0；學習紀錄顯示學習指標（近 4 週 0/3/0/0 講）與資料照護；使用統計記錄頁面切換；測驗選項（`<div>`）可用 Enter 選取。App 內建瀏覽器面板不支援 service worker（註冊時回報 unknown error），離線功能以 Playwright Chromium 驗證。
- **資料庫遷移**：新表 `feature_usage`（`d7e8f9a0b1c2`，只新增表）。`agentctl check` 會對設定的資料庫執行 `alembic upgrade head`，因此實際資料庫已經升級。

## 6. 未決問題

- 無。

## 相關文件

- [ADR-021](../adr/021-strict-style-csp-scheduler-remote-token.md)
- [ADR-023](../adr/023-device-sessions-bundle-shared-engine-release-statuses.md)
- [SPEC-033](033-fourth-review-fixes.md)
- [SPEC-039](039-remote-login-page.md)
