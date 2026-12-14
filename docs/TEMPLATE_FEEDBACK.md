# 給專案模板的改進建議 (TEMPLATE_FEEDBACK)

> 使用者說「以後每個專案都要這樣」的規則與個人習慣記在這裡（AGENTS.md 核心規則 11），由使用者決定是否更新專案模板。只適用本專案的規則寫在 `docs/standards/PROJECT_RULES.md`。

## 2026-12-14（期末簡報與 v0.2.0 發布）

### 使用者的要求

1. **測試與設定一律串成 CLI 指令**：所有測試、環境設定都盡量做成指令，避免手動設定。例：Open WebUI 要接 MCP，也用指令處理，不要到網頁上一項項點。理由：AI 能直接執行、結果可重現。
2. **動工前先多角度設計**：寫 implementation plan 時，先讓 UI/UX、資安、DevOps、測試等專業角色各自提出要求，再開始實作（這次的 11 種角色審核是做完才做，改得很辛苦）。
3. **用 PPT 畫簡易介面給 Agent**：「設計感」難用文字描述；先畫線框圖，連同規格交給 Agent，當作驗收對照圖。
4. **模板可加入更多專業測試，依專案需要開啟**：CRUD 測試（每種資料的新增／讀取／修改／刪除含權限與錯誤）、壓力／負載測試（Locust、k6）、資安掃描（Bandit、Semgrep、OWASP ZAP）、無障礙與視覺回歸（axe、Playwright 截圖比對）。

### Agent 的觀察（建議，待使用者決定）

- **端到端測試不能依賴本機常駐服務**：ISSUE-102 中，本機開著 ESP32 Bridge 讓測試一直通過，只有 CI 的乾淨機器失敗，紅燈持續 4 次。建議模板的驗收流程加一步「在沒有本機周邊服務的環境跑 e2e」，並讓推送後查看 CI 成為強制步驟（例如 pre-push 後自動等待 CI 結果）。

## 2026-12-14（盤點 known-issues 與 ADR，可推廣到其他專案的做法）

> 已對照母版 `01 project_template`（`198555e`）：母版已有的 SO_REUSEADDR、NoCacheStaticFiles、Request-Scoped DB Session、`safe_resolve_under`、CSRF pack、`test_web_contracts` 不再列入。用表格是因為母版的 `collect_feedback.py` 只讀表格列。

| 日期 | 建議 | 來源（對話 / 任務） | 狀態 |
| 2026-12-14 | **測試隔離守衛**：`tests/__init__.py` 把 `DATA_DIR`、登入／憑證資料夾指到暫存資料夾並擋掉對外連線；設定的預設路徑一律讀環境變數，不寫死真實路徑。建議放 `tests/` 範本 + `testing/virtual_testing.md`。 | gemini-notebook-study-studio / ISSUE-015、ISSUE-094、ADR-024 | 待決定 |
| 2026-12-14 | **config 以外禁止呼叫 `load_config()`**：`DATA_DIR` 子路徑集中在 `AppConfig`，由 entrypoints 注入；code-review-guard 加規則擋下。建議放 `review_guard.py` + `architecture/layers.md`。 | gemini-notebook-study-studio / ISSUE-063 | 待決定 |
| 2026-12-14 | **SQLite 還原用 backup API，不可複製檔案**：WAL 模式下旁邊的 `-wal` 會在下次開啟時把複製回去的資料蓋掉；母版附 `db-restore` 指令（還原前先備份目前資料庫）。建議放 `env/install_and_update.md` + 範本 service。 | gemini-notebook-study-studio / ISSUE-095 | 待決定 |
| 2026-12-14 | **跨程序寫同一檔案要加 `fcntl.flock` 檔案鎖**，暫存檔名每個程序不同；`threading.Lock` 只管同一程式（網頁與 MCP 是兩個程序）。建議放 `coding/data_guard.md` + 共用 `atomic_write` 工具。 | gemini-notebook-study-studio / ISSUE-075 | 待決定 |
| 2026-12-14 | **每個 except 都要記 log**：MCP 工具與 service 不能只把錯誤包成 JSON 回給 AI，要 `logger.warning(..., exc_info=True)`；code-review-guard 擋下 `except: pass`。 | gemini-notebook-study-studio / ISSUE-093 | 待決定 |
| 2026-12-14 | **日期規則**：資料庫存 UTC；給人看的「今天」、倒數、週別用本機時區（`now.astimezone().date()`），不可用 `datetime.now(UTC).date()`。建議放 `coding/principles.md`。 | gemini-notebook-study-studio / ISSUE-090、ADR-022 | 待決定 |
| 2026-12-14 | **API 範本：422 處理器用 `jsonable_encoder`**，否則 text/plain 或壞掉的 JSON 讓處理器本身出錯而回 500。 | gemini-notebook-study-studio / ISSUE-084 | 待決定 |
| 2026-12-14 | **API 範本：遮蔽 token 的 log 過濾器掛到 `uvicorn.access`、`uvicorn.error` 與 root handler**；uvicorn 存取 log 在中介層之前就記下原始網址。 | gemini-notebook-study-studio / ISSUE-085 | 待決定 |
| 2026-12-14 | **API 範本：HEAD 另外用 `add_api_route(..., methods=["HEAD"], include_in_schema=False)` 註冊**，避免與 GET 共用 operationId，OpenAPI 重複會讓 Open WebUI 匯入出錯。 | gemini-notebook-study-studio / ISSUE-087 | 待決定 |
| 2026-12-14 | **前端禁用 `window.prompt/confirm/alert`**：在 App 內建瀏覽器失效；母版附頁內 `askText/askConfirm/askPick` 對話框（Enter 確認、Esc 取消、內容過長時按鈕不跑出畫面）。 | gemini-notebook-study-studio / ISSUE-076、ISSUE-074 | 待決定 |
| 2026-12-14 | **嚴格 CSP 範本**：`script-src 'self'`、`style-src 'self'`，不用 `unsafe-inline`，事件改 `data-on-*` 受限分派；Markdown 渲染擋 `javascript:` 連結（AI 產出可能被提示注入）。 | gemini-notebook-study-studio / ADR-019、ADR-021、ISSUE-046 | 待決定 |
| 2026-12-14 | **選用的本機周邊連線（WebSocket 等）預設關閉、由設定開關啟用**：連線失敗的錯誤由瀏覽器寫進主控台，JS 擋不掉，會讓 CI 端到端測試失敗；且只在有裝置的開發機驗證會漏掉。 | gemini-notebook-study-studio / ISSUE-102 | 待決定 |
| 2026-12-14 | **匯入壓縮檔防護**：解開前逐項比對 manifest（只收列出的一般檔、大小相符、總量上限），SHA-256 分塊計算，tar／OS 錯誤轉成 400，SQL 識別字跳脫。 | gemini-notebook-study-studio / ISSUE-100、ADR-026 | 待決定 |
| 2026-12-14 | **網頁伺服器啟動時收緊權限**：`.env` 與資料庫 600、`DATA_DIR` 700（目前只有 `doctor` 會做）；匯出檔定期清理，不要一直累積。 | gemini-notebook-study-studio / ISSUE-101 | 待決定 |
| 2026-12-14 | **`scripts/ci_status.py` + README CI 徽章**：推送後只看目前分支、等 HEAD 的每個 workflow 都有結果，失敗 exit 1；避免 CI 連續紅燈沒人發現、或把 Dependabot 分支的 run 當成 main。 | gemini-notebook-study-studio / ISSUE-081、ISSUE-088 | 待決定 |
| 2026-12-14 | **`docs/.nojekyll`**：GitHub Pages 的 Jekyll 會把文件中的 `{{` 當 Liquid 樣板而建置失敗。 | gemini-notebook-study-studio / ISSUE-081 | 待決定 |
| 2026-12-14 | **dependabot.yml 預設忽略 semver-major；CI 的 push 只跑 main**，PR 不再跑兩次、受上游版本上限限制的套件不會每週失敗。 | gemini-notebook-study-studio / ISSUE-089 | 待決定 |
| 2026-12-14 | **公開 repo 去識別化**：範例設定用 example.com 與中性名稱，測試與紀錄不放真實資料；發布前用 `publish_public.py` 掃描個資，公開版預設資料夾名稱與開發版不同。 | gemini-notebook-study-studio / ISSUE-096、ISSUE-098、ADR-025、ADR-027 | 待決定 |
