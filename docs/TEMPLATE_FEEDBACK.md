# 給專案模板的改進建議 (TEMPLATE_FEEDBACK)

> 使用者說「以後每個專案都要這樣」的規則與個人習慣記在這裡（AGENTS.md 核心規則 11），由使用者決定是否更新專案模板。只適用本專案的規則寫在 `docs/standards/PROJECT_RULES.md`。

## 2026-12-14（期末簡報與 v0.2.0 發布）

> 原本是條列，2026-12-14 轉成表格列（文字不變），母版的 `collect_feedback.py` 才讀得到。

| 日期 | 建議 | 來源（對話 / 任務） | 狀態 |
|---|---|---|---|
| 2026-12-14 | **測試與設定一律串成 CLI 指令**：所有測試、環境設定都盡量做成指令，避免手動設定。例：Open WebUI 要接 MCP，也用指令處理，不要到網頁上一項項點。理由：AI 能直接執行、結果可重現。 | gemini-notebook-study-studio / 使用者的要求（期末簡報 p.38 ③） | 待決定 |
| 2026-12-14 | **動工前先多角度設計**：寫 implementation plan 時，先讓 UI/UX、資安、DevOps、測試等專業角色各自提出要求，再開始實作（這次的 11 種角色審核是做完才做，改得很辛苦）。 | gemini-notebook-study-studio / 使用者的要求（期末簡報 p.38 ①） | 待決定 |
| 2026-12-14 | **用 PPT 畫簡易介面給 Agent**：「設計感」難用文字描述；先畫線框圖，連同規格交給 Agent，當作驗收對照圖。 | gemini-notebook-study-studio / 使用者的要求（期末簡報 p.38 ②） | 待決定 |
| 2026-12-14 | **模板可加入更多專業測試，依專案需要開啟**：CRUD 測試（每種資料的新增／讀取／修改／刪除含權限與錯誤）、壓力／負載測試（Locust、k6）、資安掃描（Bandit、Semgrep、OWASP ZAP）、無障礙與視覺回歸（axe、Playwright 截圖比對）。 | gemini-notebook-study-studio / 使用者的要求（期末簡報 p.38 ④） | 待決定 |
| 2026-12-14 | **端到端測試不能依賴本機常駐服務**（Agent 的觀察）：ISSUE-102 中，本機開著 ESP32 Bridge 讓測試一直通過，只有 CI 的乾淨機器失敗，紅燈持續 4 次。建議模板的驗收流程加一步「在沒有本機周邊服務的環境跑 e2e」，並讓推送後查看 CI 成為強制步驟（例如 pre-push 後自動等待 CI 結果）。 | gemini-notebook-study-studio / ISSUE-102 | 待決定 |

## 2026-12-14（盤點 known-issues 與 ADR，可推廣到其他專案的做法）

> 已對照母版 `01 project_template`（`198555e`）：母版已有的 SO_REUSEADDR、NoCacheStaticFiles、Request-Scoped DB Session、`safe_resolve_under`、CSRF pack、`test_web_contracts` 不再列入。用表格是因為母版的 `collect_feedback.py` 只讀表格列。

| 日期 | 建議 | 來源（對話 / 任務） | 狀態 |
|---|---|---|---|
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

## 2026-12-14（期末簡報整理出的開發方法：流程、設計、資安、測試）

> 來源是期末報告簡報（`DATA_DIR/final-submission/期末專題報告簡報.pdf`，82 頁）裡實際用過的方法。已對照母版：母版有 `testing/sdd_bdd_tdd.md` 規範與 `taste_design.md` 的 ASCII 原型關卡，但沒有追蹤工具、HTML 原型、多角色計畫、OWASP／Twelve-Factor 對照、CI 範本、`update.sh`。和上一節重複的（CSP、測試隔離、ci_status 等）不再列。

| 日期 | 建議 | 來源（對話 / 任務） | 狀態 |
|---|---|---|---|
| 2026-12-14 | **【流程】SDD → BDD → TDD 的追蹤工具**：母版只有規範文件，缺工具。附 `scripts/spec_trace.py`：列出每份規格的驗收項（S1、R1…），測試以 `@spec SPEC-NNN Sx` 標註，任何驗收項沒有對應測試就擋。規格範本固定 6 段（目標、使用情境、需求、介面／API、驗收標準 Given/When/Then、未決問題），並必寫「不做什麼」（最常用來擋 AI 自己加功能）。不用 Cucumber，只用 Gherkin 句型。 | gemini-notebook-study-studio / 簡報 p.17–18、附錄 C-2～C-4；SPEC-031 R9 | 待決定 |
| 2026-12-14 | **【流程】多角色 implementation plan 範本與 skill**：寫實作計畫時，由 11 個角色（PM、SA、UX/UI、架構、前端、後端、全端、行動、資料、QA、DevOps／資安）各自列出要求與驗收條件，合併進規格後才動工；完成後再用同一組角色審核一輪。母版提供 `docs/specs/_PLAN_TEMPLATE.md`（每角色一節）與對應 skill。這次 8 輪審核是做完才做，產出 SPEC-030～037。 | gemini-notebook-study-studio / 簡報 p.19、p.38 ①；SPEC-031 | 待決定 |
| 2026-12-14 | **【設計】可點擊的 HTML mockup 原型關卡**：母版目前只要求 ASCII 線框。改為動工前先做 3～5 版可點擊的 HTML 原型，放在 `docs/design/version_NN_*.html`，再用 `mockups_gallery.html` 並排比較，使用者選定後才套用到正式程式；原則是「先生成示意圖給我看，不要修改程式」。可搭配使用者的 PPT 線框圖當驗收對照圖。 | gemini-notebook-study-studio / 簡報 p.7、p.22；`docs/design/` | 待決定 |
| 2026-12-14 | **【設計】靜態 Demo 版自動部署**：`scripts/build_demo.py` 把真實前端配上虛構資料，做成不需伺服器的示範網頁（操作只存在瀏覽器），由 `pages.yml` 部署到 GitHub Pages；簡報也一起部署。讓老師、使用者不用安裝就能試。 | gemini-notebook-study-studio / 簡報 p.4、p.11；`scripts/build_demo.py` | 待決定 |
| 2026-12-14 | **【流程】AI 協作對話方法寫進 `MULTI_AGENT_COLLABORATION.md`**：①動工前用 `/plan`＋`/grill-me` 讓 AI 先追問需求；②在截圖上圈出具體問題；③請 AI 換角色（心理學＋教育＋設計師）嚴格批判；④一個 AI 寫計畫或 prompt、另一個執行，再把執行紀錄貼回來核對；⑤AI 的審核報告交給另一個 AI 逐條對照程式碼驗證，避免誤判；⑥對話太長就產生交接 prompt、開新對話。 | gemini-notebook-study-studio / 簡報 p.21–22 | 待決定 |
| 2026-12-14 | **【流程】動工前 Spike、動手時 Dry-run**：最難的一步先寫小程式做技術驗證（例：只勾一份 PDF 生成並下載），確認可行才開工；改真資料前一律先備份、先預覽影響範圍、經同意才執行；只封存不刪除。 | gemini-notebook-study-studio / 簡報 p.26 | 待決定 |
| 2026-12-14 | **【流程】多個 AI 同時開工的規則**：同一時間只讓一個 AI 寫程式，另一個只讀；需要平行時用 git worktree 開獨立資料夾；提交時只提交自己改的路徑。兩個 AI 同時重構與收工曾讓測試全壞。 | gemini-notebook-study-studio / 簡報附錄 B-6 | 待決定 |
| 2026-12-14 | **【流程】ISSUE 範本把「防回歸」設為必填**：固定 4 段（現象、根本原因、修正、防回歸），防回歸必須寫出測試檔名，根本原因要寫到程式層級，不能寫「AI 寫錯」；沒有測試的 ISSUE 不算修完。AI 最常見的修法是把症狀蓋掉（如用填色蓋住側欄空隙）。 | gemini-notebook-study-studio / 簡報附錄 B-5、C-6、C-7 | 待決定 |
| 2026-12-14 | **【流程】依專案規模分級套用**：週末小腳本只需資料放程式外、問題紀錄、幾個測試；會用幾個月再加規格、分層、交接看板；要給別人用才上全套（多角色審核、一鍵安裝、公開／私人版分開）。建議 `new_project` 加 `--tier small/medium/full`，全套流程對小工具反而拖慢。 | gemini-notebook-study-studio / 簡報 p.39 | 待決定 |
| 2026-12-14 | **【架構】單一組裝點 `entrypoints/composition.py`**：`build_core_services(cfg, engine, **overrides)` 是唯一組裝服務的地方，網頁、HTTP、MCP 三入口共用，測試用 `overrides` 換成假的外部服務。不用 DI 框架，一個函式最好懂。 | gemini-notebook-study-studio / 簡報附錄 C-10；ADR-022 | 待決定 |
| 2026-12-14 | **【架構】技術債「只減不增」上限**：code-review-guard 設 Mixin 上限（本專案 29 → 0）與籠統 `except Exception` 上限（≤ 34），數字只能往下調，分次還清。Mixin 是 AI 為了把檔案拆到 450 行內引進的，結果造成難追的耦合。 | gemini-notebook-study-studio / 簡報 p.28、附錄 C-12；SPEC-033、SPEC-037 | 待決定 |
| 2026-12-14 | **【架構】用 OpenAPI 綁住前後端**：`scripts/gen_api_types.py` 從 openapi.json 產生前端 TypeScript 型別，測試檢查型別檔沒有過期；JS 全部開 `// @ts-check`（`jsconfig.json`，只做型別檢查不產生檔案）；純函式用 `node --test` 測。型別檢查曾找出 4 個真的 JS 錯誤。 | gemini-notebook-study-studio / 簡報附錄 C-17；SPEC-031 R16–R17、ISSUE-086 | 待決定 |
| 2026-12-14 | **【架構】API 範本內建的三樣東西**：①冪等鍵中介層 `Idempotency-Key`，結果存資料庫（不同程序也有效）、同鍵不同內容回 422；②統一錯誤格式 `{"detail","code","hint"}`，例外類型對應狀態碼、500 不洩漏內部訊息；③前端共用狀態元件（讀取中／逾時／錯誤／空白，各有下一步按鈕）與有逾時的 `fetchJson`。 | gemini-notebook-study-studio / 簡報附錄 C-25；SPEC-031 R10、R11、R14 | 待決定 |
| 2026-12-14 | **【架構】SQLite 連線預設**：每個連線設 `journal_mode=WAL`、`busy_timeout=5000`，讓網頁、MCP、watch 多程序寫入時等待而不是失敗；伺服器每 7 天自動 `PRAGMA integrity_check` 並備份，CLI 有 `db-check`。 | gemini-notebook-study-studio / SPEC-031 R5、R13 | 待決定 |
| 2026-12-14 | **【安裝】補上 `scripts/update.sh`**：母版有 install 沒有 update。流程：停伺服器 → 用 SQLite backup API 備份 → 更新到版本標籤 → `alembic upgrade` → 補建資料夾；`install.sh` 重跑不覆蓋 `.env` 與設定。`agentctl check` 檢查「改了資料表卻沒寫遷移」。 | gemini-notebook-study-studio / 簡報 p.33、附錄 C-15；ADR-024 | 待決定 |
| 2026-12-14 | **【規範】新增 Twelve-Factor 對照表**：`docs/standards/architecture/twelve_factor.md` 列 12 條原意，每個專案在 ARCHITECTURE.md 填「照做／調整／不適用」與理由。本專案 6 照做、5 調整、1 不適用；最重要的是第 III 條（設定放環境變數）。 | gemini-notebook-study-studio / 簡報附錄 C-20 | 待決定 |
| 2026-12-14 | **【資安】新增 OWASP Top 10:2025 對照表**：`docs/standards/security/owasp_top10.md` 列 A01～A10，每個專案逐條填對應做法與 ISSUE 編號；多角色審核的資安角色以它為檢查清單。附各項標準防法頁：CSP、CSRF（Origin／Sec-Fetch-Site 檢查）、路徑穿越（`validate_path_segment`＋`ensure_within_roots`，介面上一律用選的、不讓手打路徑）、冪等鍵、最小權限（AI 也當成要限權的使用者）。 | gemini-notebook-study-studio / 簡報 p.24–25、附錄 C-21～C-26 | 待決定 |
| 2026-12-14 | **【資安】「開工第一天」資安清單**：建立專案時就做，不要事後補：秘密只放 .env 並自動掃描、範例檔不放真資料；檔案權限 600；只聽本機並檢查 Host 標頭；token 不放網址、不進 log；AI 產出當成不可信內容；路徑鎖在資料夾內、壓縮檔先檢查再解；改資料要 confirm 並擋 CSRF；測試不碰真帳號；套件漏洞與授權掃描（禁用 AGPL 套件）；公開前檢查個資。另加一條給使用者：帳密不要貼進 AI 對話，寫進 .env 再請 AI 讀。 | gemini-notebook-study-studio / 簡報 p.25 | 待決定 |
| 2026-12-14 | **【資安】AI 產出與下載的 HTML 放沙箱**：AI 產生或下載的學習網頁用 sandbox iframe 顯示，只經 `postMessage` 回傳進度；AI 產出顯示前一律跳脫。提示注入曾能經 AI 產出的連結呼叫「刪除課程」，前端有 59 處受影響。 | gemini-notebook-study-studio / 簡報 p.24；ADR-016、ISSUE-046 | 待決定 |
| 2026-12-14 | **【測試】CI 範本 `ci.yml`**：依序跑安裝依賴 → 前端型別檢查 → `pnpm audit` → 目錄樹 → `agentctl check` → 測試＋覆蓋率門檻（`fail_under`，本專案 82%）→ `pip-audit`；任何一步失敗就紅燈。另附 `pages.yml`。 | gemini-notebook-study-studio / 簡報附錄 C-8；SPEC-031 R6–R8、SPEC-032 | 待決定 |
| 2026-12-14 | **【測試】Playwright 端到端測試範本**：在隔離資料上啟動真的伺服器（`tests/e2e/live_server.py`），走過每一頁與主要流程，要求 CSP 違規 0、主控台錯誤 0、每個互動元素可用 Tab 到達且有焦點框、文字對比 ≥ 4.5:1（`contrast_failures.js`），並跑一次 WebKit（Safari）。 | gemini-notebook-study-studio / 簡報 p.34；SPEC-031 R6、R15；`tests/e2e/` | 待決定 |
| 2026-12-14 | **【測試】快速測試組**：另設一組約 1 分鐘內跑完的快速測試（本專案 46 秒），開發中常跑；完整測試留給 pre-commit 與 CI。 | gemini-notebook-study-studio / 簡報 p.26 | 待決定 |
