# 給專案模板的改進建議 (TEMPLATE_FEEDBACK)

> 使用者說「以後每個專案都要這樣」的規則與個人習慣記在這裡（AGENTS.md 核心規則 11），由使用者決定是否更新專案模板（`~/Desktop/projects/01 project_template`）。只適用本專案的規則寫在 `docs/standards/PROJECT_RULES.md`。

## 怎麼讀這份文件

- **來源**：2026-12-14 全面盤點本專案（v0.2.0）後整理：`AGENTS.md`、`docs/standards/PROJECT_RULES.md`、28 份 ADR、102 份 ISSUE、43 份 SPEC、`scripts/` 的 19 支專案腳本、`.github/workflows/`、`tests/` 的結構與守衛、`.agents/` 框架被本專案改過的地方、本機對話摘要的「使用者習慣」段落，以及期末報告簡報（`DATA_DIR/final-submission/期末專題報告簡報.pdf`，82 頁）。
- **總表**只放一句話摘要，給母版的 `scripts/collect_feedback.py` 讀（它只讀表格列）。**每一條的完整說明在下方同編號的小節**：為什麼需要、本專案怎麼做（可以直接照抄的檔案）、建議母版放哪裡、怎麼驗收、出處。
- **已對照母版**（`01 project_template` commit `198555e`）：母版已有的 SO_REUSEADDR／TIME_WAIT 處理、`NoCacheStaticFiles`、Request-Scoped DB Session、`safe_resolve_under`、CSRF pack、`test_web_contracts`、`testing/sdd_bdd_tdd.md` 規範、`taste_design.md` 的 ASCII 原型關卡，不再重複提；有部分重疊的會寫明「母版目前有什麼、還缺什麼」。
- **和私人 repo 的關係**：本專案前身 `notebooklm-batch-studio`（私人、已封存）的 `docs/TEMPLATE_FEEDBACK.md` 有 42 列建議（9 列母版已採用、33 列待決定）。2026-12-14 已逐列比對並整合進本檔（對照見「與 notebooklm-batch-studio 舊建議的整合對照」一節），私人 repo 那 33 列的狀態改為「已整合（移至 gemini-notebook-study-studio …）」。**母版處理時以本檔為準。**
- **寫法規則**（使用者要求，2026-12-14）：TEMPLATE_FEEDBACK 不要精簡，每條都要寫清楚為什麼、怎麼做、放哪裡、怎麼驗收、出處，否則母版看不懂。母版範本的說明也照這個寫法。
- **狀態**只用：`待決定`（新建議）、`已採用`（母版已更新）、`不採用`。
- **編號**：A 使用者要求與協作習慣、B 流程與框架工具、C 架構與後端、D 網頁前端、E 資安、F 測試與 CI、G 安裝、更新與維運。

## 總表

| 日期 | 建議 | 來源（對話 / 任務） | 狀態 |
|---|---|---|---|
| 2026-12-14 | **A1【使用者要求】測試與設定一律串成 CLI 指令**：能用指令做的就不手動設定（例：Open WebUI 接 MCP 也用指令），AI 能直接執行、結果可重現（詳見 A1） | gemini-notebook-study-studio / 使用者要求（簡報 p.38 ③） | 已採用（01 project_template SPEC-003 階段 3） |
| 2026-12-14 | **A2【使用者要求】動工前的多角色實作計畫**：寫 implementation plan 時先讓 11 個專業角色各自提要求與驗收條件，合併進規格後才動工（詳見 A2） | gemini-notebook-study-studio / 使用者要求（簡報 p.38 ①）、SPEC-031 | 已採用（01 project_template SPEC-003 階段 4） |
| 2026-12-14 | **A3【使用者要求】介面先畫再做：PPT 線框圖＋多版可點擊 HTML 原型**：使用者用 PPT 畫線框圖當驗收對照圖；Agent 先做 3～5 版 HTML 原型並排比較，選定後才改正式程式（詳見 A3） | gemini-notebook-study-studio / 使用者要求（簡報 p.38 ②、p.22）、ADR-007、`docs/design/` | 已採用（01 project_template SPEC-003 階段 5） |
| 2026-12-14 | **A4【使用者要求】可依需要開啟的專業測試**：CRUD、壓力／負載（Locust、k6）、資安掃描（Bandit、Semgrep、OWASP ZAP）、無障礙與視覺回歸（axe、Playwright 截圖比對）（詳見 A4） | gemini-notebook-study-studio / 使用者要求（簡報 p.38 ④） | 已採用（01 project_template SPEC-003 階段 6：[testing.optional] 與 agentctl check --extra） |
| 2026-12-14 | **A5【協作】和 AI 對話的固定方法**：先讓 AI 追問需求、先出圖不改程式、截圖上圈問題、請 AI 換角色批判、一個 AI 寫計畫另一個做、AI 的報告交給另一個 AI 逐條核對、對話太長就交接換新對話（詳見 A5） | gemini-notebook-study-studio / 簡報 p.21–22、2026-12-08 對話摘要 | 已採用（01 project_template SPEC-003 階段 6：MULTI_AGENT_COLLABORATION.md §8，參考用） |
| 2026-12-14 | **A6【協作】UI 檢查固定做法**：桌面／平板／手機三種尺寸 × 日光／暗夜兩種模式都看，先給截圖與問題清單、確認後才動手（詳見 A6） | gemini-notebook-study-studio / 2026-12-14 對話摘要；延續私人 repo 2026-11-15 | 已採用（01 project_template SPEC-003 階段 5） |
| 2026-12-14 | **A7【協作】自動化優先、零手動、網頁路徑一律用選的**：使用者不手打路徑、不複製貼上；能在網頁點選或背景自動完成的就自動完成（詳見 A7） | gemini-notebook-study-studio / PROJECT_RULES（2026-11-25 定案）、ISSUE-077～079 | 已採用（01 project_template SPEC-003 階段 5） |
| 2026-12-14 | **A8【協作】報告與簡報的寫法**：就事論事、專業名詞附英文全名與白話解釋、真實資料去識別化、別人的圖只用開放授權並標註（詳見 A8） | gemini-notebook-study-studio / 2026-12-14 對話摘要 | 已整合（移至 01 project_template SPEC-003 R7.1 選用模組，之後另開規格） |
| 2026-12-14 | **A9【協作】推送與收工的口語約定**：說「推上去」才推送、「收工」代表同意更新文件並推送；多個 Agent 共用資料夾時，收工只提交自己的檔案並等對方做完（詳見 A9） | gemini-notebook-study-studio / 2026-12-08 摘要、私人 repo 對話摘要 | 已採用（01 project_template SPEC-003 階段 3） |
| 2026-12-14 | **A10【協作】整合或退役舊專案時的完整移植清單**：不只搬功能程式，測試、fixtures、規格、ISSUE、ADR、程序鎖等配套一起搬（詳見 A10） | gemini-notebook-study-studio / ISSUE-052、053、054→057、ADR-011、ADR-012 §5 | 已採用（01 project_template SPEC-003 階段 4） |
| 2026-12-14 | **A11【協作】新舊專案完全分開**：新專案用新的 DATA_DIR、登入資料夾、埠號與預設名稱，舊專案只留作紀錄（詳見 A11） | gemini-notebook-study-studio / ISSUE-098、SPEC-036 R5、私人 repo 對話摘要 | 已採用（01 project_template SPEC-003 階段 3） |
| 2026-12-14 | **A12【流程】依專案規模分級套用**：週末小腳本／會用幾個月／要給別人用，三級各自要做到哪裡；`new_project` 加 `--tier`（詳見 A12） | gemini-notebook-study-studio / 簡報 p.39 | 已採用（01 project_template SPEC-003 階段 3） |
| 2026-12-14 | **B1【流程】SDD→BDD→TDD 的追蹤工具 `spec_trace.py`**：測試標註 `@spec SPEC-NNN Sx`，沒有測試的驗收情境會被 CI 擋下；舊規格至少被一個測試引用；被取代的情境標 `[Superseded by ADR-NNN]`（詳見 B1） | gemini-notebook-study-studio / SPEC-031 R9、SPEC-032 R28、SPEC-037 R2；延續私人 repo 2026-12-02 | 已採用（01 project_template SPEC-003 階段 4） |
| 2026-12-14 | **B2【流程】規格範本補強**：必寫「不做什麼」、需求 R 與驗收 S 都編號、規格狀態要和實際一致（詳見 B2） | gemini-notebook-study-studio / 簡報附錄 C-4、SPEC-032 R28–R29 | 已採用（01 project_template SPEC-003 階段 4） |
| 2026-12-14 | **B3【流程】ISSUE 範本把「防回歸」設為必填**：寫出測試檔名、根本原因寫到程式層級、程式碼註解加 `Refs: ISSUE-NNN`、外部根因只能標「已規避」（詳見 B3） | gemini-notebook-study-studio / 簡報附錄 B-5、C-6、C-7 | 已採用（01 project_template SPEC-003 階段 4） |
| 2026-12-14 | **B4【流程】動工前 Spike、動手時 Dry-run、只封存不刪除**（詳見 B4） | gemini-notebook-study-studio / 簡報 p.26、ADR-015、SPEC-016 | 已採用（01 project_template SPEC-003 階段 6：coding/data_guard.md RULE-DATA-006～008） |
| 2026-12-14 | **B5【流程】多個 AI 同時開工的規則**：同一時間只有一個 AI 寫程式；要平行就用 git worktree；提交只提交自己改的路徑（詳見 B5） | gemini-notebook-study-studio / 簡報附錄 B-6、2026-12-08 對話摘要 | 已採用（01 project_template SPEC-003 階段 3） |
| 2026-12-14 | **B6【框架】任務卡加 `deferred`（使用者暫停）與 `waiting_user`（等使用者驗收）**：本專案已改好 `.agents/bin/agent_task.py` 與 `finish.py`，可直接併回母版（詳見 B6） | gemini-notebook-study-studio / SPEC-033 R4、ADR-023；延續私人 repo 2026-12-02 | 已採用（01 project_template SPEC-003 階段 0） |
| 2026-12-14 | **B7【框架】`finish --tag` 發版時同步更新 `uv.lock` 的版本**：否則 CI 的 `uv sync --locked` 在發版 commit 失敗；本專案 `finish.py` 已改好（詳見 B7） | gemini-notebook-study-studio / `tests/test_release_gate.py`（v0.1.1 CI 失敗） | 已採用（01 project_template SPEC-003 階段 0） |
| 2026-12-14 | **B8【框架】測試指令一律 `discover -s tests -t . -b`**：`-t .` 讓測試隔離守衛先載入，`-b` 讓測試輸出只在失敗時顯示；`compliance-scanner`、`tdd-bugfix` 已在本專案改好（詳見 B8） | gemini-notebook-study-studio / ADR-024、SPEC-030 R10 | 已採用（01 project_template SPEC-003 階段 0） |
| 2026-12-14 | **B9【框架】任務卡狀態只能經 `agentctl` 改，`check` 比對卡片與交接看板**（詳見 B9） | gemini-notebook-study-studio / 延續私人 repo 2026-11-30 | 已採用（01 project_template SPEC-003 階段 0） |
| 2026-12-14 | **B10【流程】`docs/ROADMAP.md` 的「待你測試」清單**：Agent 能自己驗證的就驗證；需要使用者本人（帳號、手機、額度、外部 App）的寫成有步驟與達標條件的清單（詳見 B10） | gemini-notebook-study-studio / PROJECT_RULES、`docs/ROADMAP.md`；延續私人 repo 2026-11-30 | 已採用（01 project_template SPEC-003 階段 4） |
| 2026-12-14 | **B11【流程】功能盤點由程式產生、本機使用統計、發版前功能檢討**：`feature_inventory.py`、`usage_review.py`、去留規則（詳見 B11） | gemini-notebook-study-studio / SPEC-031 R22、R29、SPEC-032 R27、SPEC-033 R12 | 已採用（01 project_template SPEC-003 階段 3） |
| 2026-12-14 | **B12【文件】`docs/architecture/GLOSSARY.md` 術語對照表**（詳見 B12） | gemini-notebook-study-studio / SPEC-031 R27 | 已採用（01 project_template SPEC-003 階段 4） |
| 2026-12-14 | **B13【流程】發版與 GitHub Release**：`release_tag.py` 取最新標籤與該版 CHANGELOG，`gh release create`，`update.sh` 預設更新到最新標籤（詳見 B13） | gemini-notebook-study-studio / SPEC-034 R4、ADR-024、ADR-027 | 已採用（01 project_template SPEC-003 階段 3） |
| 2026-12-14 | **B14【框架】把 `design-psychology-master` skill 收進母版**：本專案獨有，母版沒有（詳見 B14） | gemini-notebook-study-studio / `.agents/skills/design-psychology-master/` | 已採用（01 project_template SPEC-003 階段 5） |
| 2026-12-14 | **B15【框架】code-review-guard 的「刪除註解」誤判**：CSS 的 `#id`、Markdown 的 `#` 標題被當註解；拆檔搬移的註解也被算刪除（詳見 B15） | gemini-notebook-study-studio / 延續私人 repo 2026-11-25、2026-12-01 | 已採用（01 project_template SPEC-003 階段 0） |
| 2026-12-14 | **B16【框架】`collect_feedback.py` 認得「已整合」狀態**：建議移到另一個專案整合後，舊列標「已整合」就不再列為待決定，避免母版看到兩份（詳見 B16） | gemini-notebook-study-studio / 本次整合 notebooklm-batch-studio 的 33 列 | 已採用（01 project_template SPEC-003 階段 0） |
| 2026-12-14 | **B17【文件】規範文件盤點：補齊 OWASP、Twelve-Factor、CRUD、設計模式、可觀察性**：專案的 `docs/standards/` 與母版完全相同，SOLID／DRY／Atomic 有但精簡，其餘五份完全沒有；列出每份該放哪裡、內容在本檔哪一節（詳見 B17） | gemini-notebook-study-studio / 使用者詢問（2026-12-14）、`docs/standards/` 盤點 | 已採用（01 project_template SPEC-003 階段 6：新增 10 份規範檔並列入 STANDARDS.md） |
| 2026-12-14 | **B18【框架】graphify 要「用」而不只是「更新」**：圖譜已由 git hooks 自動更新，但 AGENTS.md 沒規定 Agent 先查圖譜，所以每次都忘記；加核心規則、指令表、新鮮度檢查與 `agentctl graph` 包裝（詳見 B18） | gemini-notebook-study-studio / 使用者要求（2026-12-14）、`graphify-out/`、`.agents/hooks/graphify-refresh.sh` | 已採用（01 project_template SPEC-003 階段 3） |
| 2026-12-14 | **B19【流程】實作計畫進版本控制：每版都存、附心智圖；TODO 與 walkthrough 的定位**：計畫目前留在 Agent 工具的暫存資料夾、每次覆蓋，無法溯源；改成 `docs/plans/` 每版一檔、附 Mermaid 心智圖，walkthrough 當驗收紀錄保留，TODO 由任務卡取代（詳見 B19） | gemini-notebook-study-studio / 使用者要求（2026-12-14）、`~/.gemini/antigravity/brain/` 盤點 | 已採用（01 project_template SPEC-003 階段 4） |
| 2026-12-14 | **B20【流程】BDD 要不要改用 Gherkin 檔＋Cucumber**：結論是預設不用，維持「規格裡寫 Given/When/Then＋`@spec` 標註＋`spec_trace`」，只對少數關鍵使用者流程選用 pytest-bdd，並加 AI 的「情境與測試內容一致」審查（詳見 B20） | gemini-notebook-study-studio / 使用者詢問（2026-12-14）、簡報 p.18、附錄 C-3 | 不採用（01 project_template SPEC-003：維持 unittest 加 @spec 標註，不引入 Gherkin／Cucumber） |
| 2026-12-14 | **B21【流程】「完整專案」的完成定義（Definition of Done）**：把本專案後期補上的能力（安裝更新、資料搬家、備份還原、存取模式、可觀察性、第一次使用、設定可自訂、文件、測試、CI、功能檢討）列成清單，`agentctl finish` 逐項檢查（詳見 B21） | gemini-notebook-study-studio / 使用者詢問（2026-12-14）、`docs/ROADMAP.md`、簡報 p.36–39 | 已採用（01 project_template SPEC-003 階段 3） |
| 2026-12-14 | **B22【框架】不同 Agent 工具的外掛、skills、MCP 要對齊**：Antigravity 裝了 chrome-devtools、modern-web-guidance、swarm 外掛與 note-studio、video-studio 的 MCP，Claude 不知道；反過來本專案的 MCP 只接在 Claude。加能力對照表、`agentctl doctor --agents` 比對與 `agentctl sync` 同步註冊（詳見 B22） | gemini-notebook-study-studio / 使用者詢問（2026-12-14）、`~/.gemini/antigravity/`、`~/.claude/skills/` 盤點 | 已採用（01 project_template SPEC-003 階段 3） |
| 2026-12-14 | **B23【流程】每次開發自動維護 ROADMAP、任務卡、計畫，不靠使用者提問**：Agent 每步都更新，開工自動顯示，收工比對對話的「下一步」與 ROADMAP，漏掉的列出來（詳見 B23） | gemini-notebook-study-studio / 使用者要求（2026-12-14）、`docs/ROADMAP.md` 標頭過期的實例 | 已採用（01 project_template SPEC-003 階段 4） |
| 2026-12-14 | **B24【流程】持續更新的文件（ROADMAP 等）怎麼防誤刪、怎麼處理放棄與改用新方法**：項目有固定編號、不刪除只改狀態（含「放棄」「被取代」並寫原因與取代者）、結束的移到「已結束」區、只用小範圍修改、工具檢查項目數不減少、決策衝突以 ADR 的取代鏈為準（詳見 B24） | gemini-notebook-study-studio / 使用者詢問（2026-12-14） | 已採用（01 project_template SPEC-003 階段 4） |
| 2026-12-14 | **B25【流程】所有紀錄文件之間要聯動，否則紀錄系統沒有實際功能**：每種文件負責一件事、用編號雙向引用；定出「誰必須連到誰」的聯動表；ADR 延後事項、未解決 ISSUE、規格未決問題都進 ROADMAP；工具檢查斷鏈、缺少的反向連結、孤兒文件與跨 repo 編號衝突（詳見 B25） | gemini-notebook-study-studio / 使用者詢問（2026-12-14）、ADR-012、013、027 的實例 | 已採用（01 project_template SPEC-003 階段 4） |
| 2026-12-14 | **B26【框架】`collect_feedback.py` 只讀「總表」，並略過已封存的專案**：目前會把檔案裡任何 4 欄以上的表格（包括詳細說明裡的對照表與它的表頭）當成建議，也會繼續收集已封存專案的列（詳見 B26） | gemini-notebook-study-studio / 2026-12-14 以 `parse_rows` 實測 | 已採用（01 project_template SPEC-003 階段 0） |
| 2026-12-14 | **B27【流程】收工時比對對話與 TEMPLATE_FEEDBACK**：使用者要求「所有討論的東西都要寫進 feedback」；收工時把對話中的通用規則、習慣、問答結論逐條對到 TEMPLATE_FEEDBACK 的編號，沒有對應的列出來補（詳見 B27） | gemini-notebook-study-studio / 使用者要求（2026-12-14） | 已採用（01 project_template SPEC-003 階段 4） |
| 2026-12-14 | **C1【架構】只有 config 讀設定、`AppConfig` 集中所有 DATA_DIR 子路徑**：其他層禁止呼叫 `load_config()`，有測試擋（詳見 C1） | gemini-notebook-study-studio / ISSUE-063、ADR-014 | 已採用（01 project_template SPEC-003 階段 2） |
| 2026-12-14 | **C2【架構】單一組裝點 `entrypoints/composition.py`**：`build_core_services(cfg, engine, **overrides)` 給 HTTP、MCP、網頁共用，測試用 overrides 換假服務（詳見 C2） | gemini-notebook-study-studio / ADR-022、SPEC-032 R21 | 已採用（01 project_template SPEC-003 階段 5） |
| 2026-12-14 | **C3【架構】錯誤類型決定狀態碼、統一錯誤格式**：`InvalidInputError`／`NotFoundError`／`ConflictError`，回應 `{"detail","code","hint"}`，422 用 `jsonable_encoder`，500 不洩漏內部訊息（詳見 C3） | gemini-notebook-study-studio / ADR-022、SPEC-031 R10、SPEC-032 R2、R7、ISSUE-084 | 已採用（01 project_template SPEC-003 階段 5） |
| 2026-12-14 | **C4【架構】技術債只減不增＋檔案 450 行就拆**：Mixin、`except Exception`、未型別提示各有上限，只能往下調（詳見 C4） | gemini-notebook-study-studio / SPEC-030 R8、SPEC-033 R10、SPEC-037；延續私人 repo 2026-12-01 | 已採用（01 project_template SPEC-003 階段 6：[quality.ceilings] 只減不增；檔案上限依使用者決定維持 500 行） |
| 2026-12-14 | **C5【架構】單一背景排程器**：週期工作都註冊到 `BackgroundScheduler`，長週期工作的上次執行時間存檔，重啟不會提早重跑（詳見 C5） | gemini-notebook-study-studio / ADR-021、SPEC-031 R25 | 已採用（01 project_template SPEC-003 階段 5） |
| 2026-12-14 | **C6【架構】背景工作佇列範本**：規劃與執行分開、啟動時救回卡住的工作、狀態只存資料庫、品質不合格進 `needs_review`、額度不足進等待、冷卻與重試上限（詳見 C6） | gemini-notebook-study-studio / ISSUE-002、035、038、ADR-005；延續私人 repo 2026-11-22 | 已採用（01 project_template SPEC-003 階段 5） |
| 2026-12-14 | **C7【架構】串接外部服務與非官方 SDK 的守則**：版本鎖定與升級清單、只用公開介面、回傳狀態也要檢查失敗、用回傳的 id 精準操作、不信任預設值（詳見 C7） | gemini-notebook-study-studio / ADR-004、ADR-020、ISSUE-003～005、016、070 | 已採用（01 project_template SPEC-003 階段 6：coding/external_services.md） |
| 2026-12-14 | **C8【架構】冪等鍵中介層 `Idempotency-Key`**：結果存資料庫、綁定請求內容雜湊、同鍵不同內容回 422（詳見 C8） | gemini-notebook-study-studio / SPEC-031 R11、SPEC-032 R6、ADR-022 | 已採用（01 project_template SPEC-003 階段 5） |
| 2026-12-14 | **C9【架構】SQLite 連線與維護預設值**：WAL、`busy_timeout`、外鍵、依網址共用 engine、`UTCDateTime`、每週完整性檢查與備份、備份只留 8 份（詳見 C9） | gemini-notebook-study-studio / SPEC-031 R5、R13、SPEC-032 R22–R23、SPEC-036 R9、ADR-023；延續私人 repo 2026-12-02 | 已採用（01 project_template SPEC-003 階段 5） |
| 2026-12-14 | **C10【架構】資料庫還原與遷移的安全做法**：還原只用 SQLite backup API（`db-restore`）、回復演練腳本、遷移檢查只在暫存資料庫與複本上跑（詳見 C10） | gemini-notebook-study-studio / ISSUE-095、ADR-024、SPEC-032 R4、SPEC-034 R6 | 已採用（01 project_template SPEC-003 階段 5） |
| 2026-12-14 | **C11【架構】寫檔三件套：原子寫入＋跨程序檔案鎖＋工作程序鎖 `RunLock`**（詳見 C11） | gemini-notebook-study-studio / ISSUE-054、057、075 | 已採用（01 project_template SPEC-003 階段 6：coding/principles.md RULE-CODE-035～036；共用寫檔工具另開 ROADMAP） |
| 2026-12-14 | **C12【架構】完整資料匯出／匯入**：manifest＋SHA-256、只匯入新安裝、匯入後遷移並改寫路徑前綴、壓縮檔先驗證再解開（詳見 C12） | gemini-notebook-study-studio / ADR-026、SPEC-036、ISSUE-100；延續私人 repo 2026-12-02 | 已採用（01 project_template SPEC-003 階段 5） |
| 2026-12-14 | **C13【架構】網頁偏好存在伺服器資料庫**：localStorage 只當首屏快取；伺服器回應前不送變更，避免舊快取蓋掉紀錄（詳見 C13） | gemini-notebook-study-studio / ADR-009、ISSUE-033 | 已採用（01 project_template SPEC-003 階段 5） |
| 2026-12-14 | **C14【架構】MCP 與 OpenAPI 細節**：`confirm` 的統一回傳、精簡工具組、給 Open WebUI 的精簡 OpenAPI、HEAD 另外註冊避免 operationId 重複（詳見 C14） | gemini-notebook-study-studio / ADR-013、SPEC-031 R12、SPEC-032 R20、ISSUE-048、087 | 已採用（01 project_template SPEC-003 階段 5） |
| 2026-12-14 | **C15【架構】時間規則：資料庫存 UTC、給人看的日期用本機時區**（詳見 C15） | gemini-notebook-study-studio / ADR-022、ISSUE-090 | 已採用（01 project_template SPEC-003 階段 5） |
| 2026-12-14 | **C16【架構】log 規則補強**：每個 except 都記 log、禁止 `except: pass`、uvicorn 存取 log 遮蔽 token（詳見 C16） | gemini-notebook-study-studio / ISSUE-085、093 | 已採用（01 project_template SPEC-003 階段 2） |
| 2026-12-14 | **C17【架構】執行狀態即時看得到：符合 OWASP 的完整 log、心跳、進度、卡住與迴圈偵測**：log 依 OWASP 規範記事件、欄位與安全事件，內建查詢、時間線與錯誤分組，分析問題不用另外寫程式；使用者分不出系統是在處理中、卡住了，還是掉進無窮迴圈；每個長工作回報階段、進度與心跳，網頁與終端機**即時**顯示進度與 log 串流，並依「心跳、進度、重複」三個訊號自動判斷「處理中／疑似迴圈／沒有反應」（詳見 C17） | gemini-notebook-study-studio / 使用者要求（2026-12-14）、ISSUE-035、054、079、097；note-studio ISSUE-050、065 | 已採用（01 project_template SPEC-003 階段 6：coding/observability.md；activity 資料表、SSE 與 logs 查詢工具另開 ROADMAP） |
| 2026-12-14 | **C18【規範】CRUD 規範**：每種資料的新增、讀取、修改、刪除在 HTTP、MCP、網頁的對應方式、狀態碼、驗證、衝突、刪除與封存、更新不清空欄位、測試矩陣（詳見 C18） | gemini-notebook-study-studio / ISSUE-006、014、034、037、065、067、簡報 p.38 ④ | 已採用（01 project_template SPEC-003 階段 6：coding/crud.md） |
| 2026-12-14 | **C19【規範】設計模式規範檔**：轉接器、儲存庫、依賴注入與組合根、組合優於繼承、工作佇列、冪等鍵、原子寫入，各自何時用、範本規則與反模式（詳見 C19） | gemini-notebook-study-studio / 簡報附錄 C-9～C-16、C-27～C-29 | 已採用（01 project_template SPEC-003 階段 6：coding/patterns.md） |
| 2026-12-14 | **D1【前端】嚴格 CSP `script-src 'self'`**：不寫 inline 事件與 script，改用 `data-on-*` 由受限文法分派（詳見 D1） | gemini-notebook-study-studio / ADR-019、SPEC-030、ISSUE-080；延續私人 repo 2026-12-01 | 已採用（01 project_template SPEC-003 階段 5） |
| 2026-12-14 | **D2【前端】嚴格 CSP `style-src 'self'`**：不寫 `style=` 與 `<style>`，改用 class、`data-style` 與 constructed stylesheet（詳見 D2） | gemini-notebook-study-studio / ADR-021、SPEC-031 R18；延續私人 repo 2026-12-02 | 已採用（01 project_template SPEC-003 階段 5） |
| 2026-12-14 | **D3【前端】禁用 `prompt/confirm/alert`，改用頁內對話框**：在 App 內建瀏覽器會失效；對話框限制高度、內容可捲動（詳見 D3） | gemini-notebook-study-studio / ISSUE-074、076；延續私人 repo 2026-11-30 | 已採用（01 project_template SPEC-003 階段 5） |
| 2026-12-14 | **D4【前端】不可信內容的顯示工具組**：`escHtml`（含引號）、`jsAttr`、`safeHttpUrl`、Markdown 連結白名單；AI 產生的整頁 HTML 放沙箱 iframe（詳見 D4） | gemini-notebook-study-studio / ADR-013、016、ISSUE-046 | 已採用（01 project_template SPEC-003 階段 5） |
| 2026-12-14 | **D5【前端】無建置的型別與契約工具鏈**：`// @ts-check`＋`jsconfig.json`、跨檔全域名稱檢查、從 OpenAPI 產生 `api.d.ts`、`node --test`（詳見 D5） | gemini-notebook-study-studio / SPEC-031 R16–R17、SPEC-032 R13、SPEC-037 R5、ISSUE-086；延續私人 repo 2026-12-02 | 已採用（01 project_template SPEC-003 階段 5） |
| 2026-12-14 | **D6【前端】載入效能**：script 由伺服器合併成帶版本的 bundle、帶 `?v=` 的檔長期快取、選擇性 gzip、大型函式庫用到才載入、最小化（詳見 D6） | gemini-notebook-study-studio / ADR-023、SPEC-032 R12、ISSUE-099 | 已採用（01 project_template SPEC-003 階段 5） |
| 2026-12-14 | **D7【前端】共用狀態元件、`apiFetch`、第一次使用與未登入畫面**（詳見 D7） | gemini-notebook-study-studio / SPEC-031 R14、SPEC-035 R3–R4、ISSUE-024、097；延續私人 repo 2026-11-22 | 已採用（01 project_template SPEC-003 階段 5） |
| 2026-12-14 | **D8【前端】無障礙基本要求**：每個欄位有標籤、焦點框、對比 ≥ 4.5:1、觸控區 ≥ 44px、狀態不只靠顏色（詳見 D8） | gemini-notebook-study-studio / SPEC-031 R15、SPEC-032 R14–R16、SPEC-036 R7 | 已採用（01 project_template SPEC-003 階段 5） |
| 2026-12-14 | **D9【前端】RWD 與瀏覽器的坑**：雙軌選擇器、Safari `vh`、`overflow-x: clip`、`scrollbar-gutter`、View Transitions、macOS 隱私詢問（詳見 D9） | gemini-notebook-study-studio / ISSUE-026、029、031、032、079 | 已採用（01 project_template SPEC-003 階段 5） |
| 2026-12-14 | **D10【前端】PWA、離線與手機**：網路優先、快取上限、寫入與登入不快取、撤銷就清快取、iOS 離線需要 HTTPS、Media Session（詳見 D10） | gemini-notebook-study-studio / SPEC-031 R19、R26、SPEC-032 R18–R19、SPEC-033 R13 | 已整合（移至 01 project_template SPEC-003 R7.1 選用模組，之後另開規格） |
| 2026-12-14 | **D11【前端】檔案與資料夾選擇器範本**：允許的根目錄、起始畫面不讀受保護資料夾、讀取中與逾時（詳見 D11） | gemini-notebook-study-studio / ISSUE-077～079、091 | 已採用（01 project_template SPEC-003 階段 5） |
| 2026-12-14 | **D12【前端】版面參考線複製完整路徑、版面拖拉微調模式**（詳見 D12） | gemini-notebook-study-studio / 延續私人 repo 2026-11-15 | 已整合（移至 01 project_template SPEC-003 R7.1 選用模組，之後另開規格） |
| 2026-12-14 | **D13【前端】平板、觸控與 Apple Pencil**（詳見 D13） | gemini-notebook-study-studio / 延續私人 repo 2026-11-15 | 已整合（移至 01 project_template SPEC-003 R7.1 選用模組，之後另開規格） |
| 2026-12-14 | **D14【前端】連本機周邊服務（WebSocket 等）預設關閉，端到端測試要在沒開周邊服務時也跑**（詳見 D14） | gemini-notebook-study-studio / ISSUE-102、ADR-028 | 已採用（01 project_template SPEC-003 階段 5） |
| 2026-12-14 | **D15【前端】靜態 Demo 版與 GitHub Pages**：用真實前端＋假資料產生單檔示範頁，CI 部署並自動重試（詳見 D15） | gemini-notebook-study-studio / SPEC-035 R8、`scripts/build_demo.py`；延續私人 repo 2026-11-22 | 已整合（移至 01 project_template SPEC-003 R7.1 選用模組，之後另開規格） |
| 2026-12-14 | **E1【資安】請求防護中介層**：跨站請求擋 403、JSON 2 MB 與上傳 100 MB 上限回 413（詳見 E1） | gemini-notebook-study-studio / ADR-022、ISSUE-083；延續私人 repo 2026-12-02 | 已採用（01 project_template SPEC-003 階段 5） |
| 2026-12-14 | **E2【資安】Host 檢查與遠端存取**：空 Host 回 400；遠端用 token 換每台裝置的 session，可個別撤銷、30 天失效、猜錯 10 次回 429，附登入頁（詳見 E2） | gemini-notebook-study-studio / ADR-021、023、SPEC-039、ISSUE-049 | 已採用（01 project_template SPEC-003 階段 5） |
| 2026-12-14 | **E3【資安】私人檔案權限**：伺服器啟動時把 `.env`、資料庫、登入資料夾收緊為 600／700（詳見 E3） | gemini-notebook-study-studio / ISSUE-101、SPEC-035 R5 | 已採用（01 project_template SPEC-003 階段 2） |
| 2026-12-14 | **E4【資安】路徑安全工具**：`validate_path_segment`、`ensure_within_roots`、用 `is_relative_to` 不用 `startswith`（詳見 E4） | gemini-notebook-study-studio / ADR-013、ISSUE-010、045、047、049 | 已採用（01 project_template SPEC-003 階段 5） |
| 2026-12-14 | **E5【資安】帳號登入**：程式不輸入、不保存密碼；需要登入的網站用獨立資料夾的真 Chrome＋CDP，登入狀態驗證後才取代舊檔（詳見 E5） | gemini-notebook-study-studio / ADR-001、002、017、ISSUE-043、053 | 已採用（01 project_template SPEC-003 階段 6：architecture/access_modes.md、coding/browser_automation.md） |
| 2026-12-14 | **E6【資安】提示注入的威脅模型**：AI 讀到的內容和 AI 的產出都當成陌生人寫的資料；會改資料的 MCP 工具一律要 `confirm`（詳見 E6） | gemini-notebook-study-studio / ADR-013、ISSUE-046、048、簡報 p.24 | 已採用（01 project_template SPEC-003 階段 6：security/prompt_injection.md） |
| 2026-12-14 | **E7【資安】供應鏈**：`pip-audit`、`pnpm audit`、Actions 用 SHA 鎖版、workflow 權限 `contents: read`、Dependabot 忽略大版本、授權檢查（禁用 AGPL）（詳見 E7） | gemini-notebook-study-studio / ISSUE-082、089、SPEC-034 R3、簡報 p.25 | 已採用（01 project_template SPEC-003 階段 2） |
| 2026-12-14 | **E8【資安】OWASP Top 10:2025 規範檔與對照表**：母版與本專案都還沒有獨立檔案；本節完整列出 10 類各自的意思、必做規則、驗證方式與範本內建防線，可直接當 `docs/standards/security/owasp_top10.md`（詳見 E8） | gemini-notebook-study-studio / 簡報附錄 C-21～C-26 | 已採用（01 project_template SPEC-003 階段 6：security/owasp_top10.md 與 ARCHITECTURE.md 對照） |
| 2026-12-14 | **E9【規範】Twelve-Factor 規範檔與對照表**：本節完整列出 12 條原文規則、白話、檢查清單、本機個人工具的調整與範本預設，可直接當 `docs/standards/architecture/twelve_factor.md`（詳見 E9） | gemini-notebook-study-studio / 簡報附錄 C-20 | 已採用（01 project_template SPEC-003 階段 6：architecture/twelve_factor.md 與 ARCHITECTURE.md 對照） |
| 2026-12-14 | **E10【資安】`SECURITY.md` 範本**（詳見 E10） | gemini-notebook-study-studio / SPEC-036 R13 | 已採用（01 project_template SPEC-003 階段 2） |
| 2026-12-14 | **E11【資安】「開工第一天」資安清單**：建立專案時就做好，不要事後補；含「帳密不要貼進 AI 對話」（詳見 E11） | gemini-notebook-study-studio / 簡報 p.25 | 已採用（01 project_template SPEC-003 階段 2） |
| 2026-12-14 | **E12【資安】公開 repo 衛生**：範例與測試去識別化、發布前掃描個資、公開版預設資料夾名稱不同、Agent 入口檔不進 git（詳見 E12） | gemini-notebook-study-studio / ISSUE-096、098、ADR-025、027、SPEC-035；延續私人 repo 2026-12-02 | 已採用（01 project_template SPEC-003 階段 2） |
| 2026-12-14 | **E13【資安】瀏覽器自動化的登入與被擋：完整解法手冊**：Google 拒絕登入、重複要求登入、登入誤判、Cloudflare 循環、出版社 403、額度限流、模型靜默降級、Playwright 卡死，各自的原因與做法（詳見 E13） | gemini-notebook-study-studio / ADR-017、SPEC-019、SPEC-022、ISSUE-041、043、053；note-studio ISSUE-025、030、039、043、050、065、066 | 已採用（01 project_template SPEC-003 階段 6：coding/browser_automation.md；Chrome 登入範本另開 ROADMAP） |
| 2026-12-14 | **E14【架構】系統存取的三種模式：直接開啟／預設 token／登入**：用一個設定 `ACCESS_MODE`（open／token／login）切換，之後可擴充 Google 帳號登入；每種模式的適用情境、必備防線與實作方式（詳見 E14） | gemini-notebook-study-studio / 使用者要求（2026-12-14）、ADR-021、023、SPEC-039；BART 研究施測系統（`~/Downloads/BART/<BART 專案資料夾>`） | 已採用（01 project_template SPEC-003 階段 5） |
| 2026-12-14 | **E15【資安】推送到 GitHub 前掃描秘密與個資（含整段要推出去的 commit 與歷史）**：現在 pre-push 只檢查使用者同意、不掃內容；pre-commit 只擋常見 key 格式、不擋 email 與個資；本次盤點發現真實課號與課名、學校代碼已在公開 repo（詳見 E15） | gemini-notebook-study-studio / 使用者要求（2026-12-14）、2026-12-14 掃描結果 | 已採用（01 project_template SPEC-003 階段 2） |
| 2026-12-14 | **E16【資安】所有帳號、密碼、token 只放 `.env`（或權限 600 的憑證檔），程式、測試、前端、預設值裡都不能出現**：範圍包括機構帳號代碼、PIN 與它的雜湊、含金鑰的網址；缺少時拒絕執行；用工具檢查（詳見 E16） | gemini-notebook-study-studio / 使用者要求（2026-12-14）、核心規則 5、2026-12-14 掃描結果 | 已採用（01 project_template SPEC-003 階段 2） |
| 2026-12-14 | **F1【測試】測試隔離守衛 `tests/__init__.py`**：資料與登入資料夾指向暫存、不讀 `.env`、擋掉非本機連線（詳見 F1） | gemini-notebook-study-studio / ISSUE-015、094、ADR-024、SPEC-034 R1–R2；延續私人 repo 2026-12-02 | 已採用（01 project_template SPEC-003 階段 2） |
| 2026-12-14 | **F2【CI】完整 CI 範本**：檢查 job 與 e2e job 平行，含型別檢查、漏洞掃描、覆蓋率、規格追蹤、產生檔過期檢查、遷移檢查（詳見 F2） | gemini-notebook-study-studio / `.github/workflows/ci.yml`、SPEC-031、032、037 R3；延續私人 repo 2026-12-02 | 已採用（01 project_template SPEC-003 階段 3） |
| 2026-12-14 | **F3【CI】`scripts/ci_status.py --wait`：推送後一定看 CI**（只看目前分支、等 HEAD 的結果）（詳見 F3） | gemini-notebook-study-studio / ISSUE-081、088、簡報附錄 B-7；延續私人 repo 2026-12-02 | 已採用（01 project_template SPEC-003 階段 3） |
| 2026-12-14 | **F4【測試】覆蓋率總門檻＋個別模組下限 `coverage_floors.py`**（詳見 F4） | gemini-notebook-study-studio / SPEC-032、SPEC-033 R6 | 已採用（01 project_template SPEC-003 階段 3） |
| 2026-12-14 | **F5【測試】瀏覽器端到端測試範本**：隔離伺服器、CSP 違規 0、主控台錯誤 0、鍵盤與對比檢查、WebKit、第一次使用流程（詳見 F5） | gemini-notebook-study-studio / `tests/e2e/`、SPEC-031 R6、SPEC-035 R3、SPEC-036 R11、ISSUE-097、102 | 已採用（01 project_template SPEC-003 階段 5） |
| 2026-12-14 | **F6【測試】隔離的手動驗收伺服器 `isolated_server.py`**：暫存資料、假的外部服務、獨立埠號，讓 Agent 和使用者點真的介面也不碰真資料（詳見 F6） | gemini-notebook-study-studio / PROJECT_RULES（實機驗收）；延續私人 repo 2026-11-30 | 已採用（01 project_template SPEC-003 階段 5） |
| 2026-12-14 | **F7【測試】快速測試組 `test_fast.py`**：開發中常跑（本專案 46 秒），完整測試留給提交前與 CI（詳見 F7） | gemini-notebook-study-studio / 2026-12-08 對話摘要、簡報 p.26 | 已採用（01 project_template SPEC-003 階段 3） |
| 2026-12-14 | **F8【測試】README 的數字與程式一致**：頁數、工具數等由測試比對（詳見 F8） | gemini-notebook-study-studio / SPEC-035 R6 | 已採用（01 project_template SPEC-003 階段 3） |
| 2026-12-14 | **F9【測試】外部服務的假物件與契約測試**：一個離線 `DummyClient`＋fixtures；換實作時用契約測試確認介面一致（詳見 F9） | gemini-notebook-study-studio / `tests/dummy_client.py`、`test_gemini_web_driver_contract.py` | 已採用（01 project_template SPEC-003 階段 5） |
| 2026-12-14 | **F10【測試】測試工具總覽**：依用途列出可用的工具（單元、屬性、變異、契約與 API 模糊測試、瀏覽器、無障礙、視覺回歸、效能與負載、資安、時間與網路假物件），標出本專案已用與建議加入的（詳見 F10） | gemini-notebook-study-studio / 使用者詢問（2026-12-14）、A4 | 已採用（01 project_template SPEC-003 階段 6：testing/optional_tests.md 工具總覽） |
| 2026-12-14 | **G1【安裝】`install.sh` 與 `update.sh`**：可重跑、不覆蓋設定；更新先停伺服器、備份、依版本標籤更新、遷移（詳見 G1） | gemini-notebook-study-studio / 核心規則 14、SPEC-034 R4、ADR-024 | 已採用（01 project_template SPEC-003 階段 3） |
| 2026-12-14 | **G2【安裝】macOS 一鍵開啟的 App 與開機自動啟動**（詳見 G2） | gemini-notebook-study-studio / `scripts/build_mac_app.sh`、`launch_app.sh`、`autostart.py`；延續私人 repo 2026-11-01 | 已整合（移至 01 project_template SPEC-003 R7.1 選用模組，之後另開規格） |
| 2026-12-14 | **G3【維運】埠號管理**：全機 `PORTS.md` 總表、正式／開發／隔離測試各用一個埠、被占用時列出是哪個程式（詳見 G3） | gemini-notebook-study-studio / PROJECT_RULES §2 | 已採用（01 project_template SPEC-003 階段 5） |
| 2026-12-14 | **G4【安裝】自動產生 Agent 工具設定檔**：`.claude/launch.json`、`.vscode/mcp.json`（詳見 G4） | gemini-notebook-study-studio / `.claude/launch.json`、`.vscode/mcp.json` | 已採用（01 project_template SPEC-003 階段 5） |
| 2026-12-14 | **G5【維運】資料保留政策**：`deleted/` 列出超過 90 天、匯出超過 30 天移走、備份只留 8 份、磁碟用量卡片（詳見 G5） | gemini-notebook-study-studio / SPEC-031 R23、SPEC-032 R23、R25、ISSUE-101 | 已採用（01 project_template SPEC-003 階段 5） |
| 2026-12-14 | **G6【維運】加密的異地備份**：`backup-export` 產生需要密碼的備份檔，不能寫到 iCloud 路徑，只還原到空資料夾（詳見 G6） | gemini-notebook-study-studio / SPEC-032 R24、SPEC-033 R8 | 已採用（01 project_template SPEC-003 階段 5） |
| 2026-12-14 | **G7【範本】補強 `--stack gas --with web` 範本，並把 BART 遷移進母版結構**：母版已有 GAS 專案類型（clasp、Node 測試、打包），但缺「靜態網頁收資料＋Apps Script 接收」需要的 fail-closed token、寫入鎖、批次去重、固定部署 ID、離線佇列與測試連線（詳見 G7） | gemini-notebook-study-studio / BART 研究施測系統（`~/Downloads/BART/<BART 專案資料夾>`） | 已整合（移至 01 project_template SPEC-003 另案：靜態網頁＋Apps Script 範本） |
| 2026-12-23 | **B28【流程】Agent 卡住、重試迴圈與長時間沒回報的停止條件**：同一錯誤第二次出現就停下來給使用者看時間軸；改使用者指定的設定、刪除遠端資料、重啟正式服務前先問；超過 10 分鐘的工作主動回報；狀態只經工具改（詳見 B28） | gemini-notebook-study-studio / TASK-002、ISSUE-114、ISSUE-116、ISSUE-117 | 待決定 |
| 2026-12-23 | **B29【流程】檢查不能用投機方式過關，一個 commit 一件事**：行數、guard、docs check 擋下時不可壓縮程式碼或改門檻；收工不可把多天多主題的改動併成一個標題不符的 commit（詳見 B29） | gemini-notebook-study-studio / TASK-002、ISSUE-116、commit 30d00f2 | 待決定 |
| 2026-12-23 | **C20【架構】瀏覽器自動化讀取 AI 回覆的完成判斷與重試**：完成＝指示器消失＋文字穩定＋結束標記三者同時成立；不用系統剪貼簿當來源；每步有限次重試；批次不開視窗；假頁面要能模擬串流與改版（詳見 C20） | gemini-notebook-study-studio / ISSUE-111～115、ISSUE-107 | 待決定 |


## 與 notebooklm-batch-studio 舊建議的整合對照

> 用條列而不是表格：母版的收集器會把任何 4 欄以上的表格列當成建議。
> 私人 repo 的 42 列逐列比對結果如下。「補充」是舊列有、本檔原本沒寫到、這次補進對應小節的細節。

**母版已採用的 9 列（不需處理，列出以便查證）**：2026-11-01 `setup_env` 的 IMPORT_HINTS；2026-11-01 埠號總表與 SO_REUSEADDR；2026-11-15 動畫與語彙一致（Motion Tokens）；2026-11-22 Request-Scoped DB Session；2026-11-22 NoCacheStaticFiles＋Host 白名單＋`is_relative_to`；2026-11-22 前端 API 路徑契約測試；2026-11-22 domain Protocol＋DummyClient；2026-11-22 入口平行領域拆分；2026-11-22 前端三件套（`api_client.js`；其中 EventBus／StateStore 與「伺服器回應前禁止回寫」見 D7、C13）。

**待決定的 33 列 → 本檔編號**：

- 2026-11-01 一鍵開啟的 macOS App → **G2**
- 2026-11-15 網頁開發流程固定順序 → **A6**
- 2026-11-15 版面參考線複製完整路徑 → **D12**
- 2026-11-15 版面拖拉微調模式 → **D12**
- 2026-11-15 跨裝置互動與 Apple Pencil → **D13**（補充：舊列原寫觸控區 ≥ 36 px，母版已改採 44 px）
- 2026-11-22 背景任務框架規範 → **C6**
- 2026-11-22 單檔無後端 Demo → **D15**
- 2026-11-25 code-review-guard 依副檔名判斷註解 → **B15**（補充：逐副檔名的註解語法對照）
- 2026-11-30 禁用原生對話框 → **D3**（補充：本專案改了 38 處）
- 2026-11-30 使用者測試追蹤習慣 → **B10**（補充：使用者原話、由 Agent 判定是否達標）
- 2026-11-30 隔離測試啟動器 → **F6**
- 2026-11-30 任務卡只經 agentctl 改 → **B9**（補充：TASK-042／043 的實例）
- 2026-12-01 `script-src 'self'` 與 data-on-* → **D1**（補充：改寫了 249 個 inline 事件）
- 2026-12-01 搬移的註解被算成刪除 → **B15**（補充：未追蹤的新檔也要算進來）
- 2026-12-01 測試指令加 `-b` → **B8**
- 2026-12-01 檔案 450 行留空間 → **C4**
- 2026-12-01 macOS 起始畫面不讀受保護資料夾 → **D11**
- 2026-12-02 CI 預設步驟 → **F2**、**F3**
- 2026-12-02 `style-src 'self'` 與 data-style → **D2**
- 2026-12-02 SQLite WAL、backup API、單一排程器、錯誤格式、冪等鍵、精簡 OpenAPI → **C9**、**C10**、**C5**、**C3**、**C8**、**C14**
- 2026-12-02 `@ts-check`、`node --test`、字串版 `wait_for_function` → **D5**、**D1**
- 2026-12-02 請求防護中介層 → **E1**
- 2026-12-02 422、token 遮蔽、遷移檢查、HEAD → **C3**、**C16**、**C10**、**C14**
- 2026-12-02 跨檔全域檢查、`api.d.ts`、功能盤點 → **D5**、**B11**
- 2026-12-02 規格追蹤分兩級 → **B1**
- 2026-12-02 `ci_status.py` 分支與 Dependabot → **F3**、**E7**
- 2026-12-02 任務卡 deferred／waiting_user → **B6**
- 2026-12-02 個別覆蓋率下限、技術債上限、engine 快取、裝置 session、script 合併 → **F4**、**C4**、**C9**、**E2**、**D6**
- 2026-12-02 測試隔離守衛 → **F1**（補充：斷網跑測試、記錄對外連線的檢查方法）
- 2026-12-02 SQLite 還原、回復演練、`update.sh` 依標籤、CI 權限 → **C10**、**G1**、**E7**
- 2026-12-02 私人開發＋去識別化公開發布、空白安裝測試 → **E12**、**F5**
- 2026-12-02 完整資料匯出／匯入、公開版資料夾名稱 → **C12**、**A11**
- 2026-12-02 WebKit e2e、欄位標籤、外鍵、LaunchAgent、公開 repo 的 GitHub 安全設定 → **F5**、**D8**、**C9**、**G2**、**E12**（補充：Dependabot 警示、自動安全修補、私下回報漏洞、main 禁止強推）

**結論**：33 列都已涵蓋，沒有遺漏；7 列的細節已補進對應小節。

---

# 詳細說明

## A. 使用者要求與協作習慣

### A1. 測試與設定一律串成 CLI 指令

- **使用者原話（2026-12-14）**：所有測試、環境設定都盡量做成指令，避免手動設定。例：Open WebUI 要接 MCP，也用指令處理，不要到網頁上一項項點。理由：AI 能直接執行、結果可重現。
- **為什麼**：手動步驟（在網頁上點設定、複製貼上路徑）AI 做不到也驗證不了，換電腦或隔一個月就忘記怎麼做；做成指令後，AI 可以直接跑並貼出輸出當證據（核心規則 2）。
- **本專案已經是指令的**：`agentctl check`、`scripts/test_fast.py`、`scripts/ci_status.py --wait`、`scripts/db_migration_check.py`、`scripts/rollback_drill.py`、`scripts/install.sh`、`scripts/update.sh`、`scripts/autostart.py install`、`scripts/isolated_server.py`、`scripts/gen_api_types.py`、`scripts/feature_inventory.py`、`scripts/release_tag.py`。**還不是指令的**：Open WebUI 接 MCP／OpenAPI 工具、Tailscale serve 設定。
- **建議母版**：
  1. `LOCAL_AI_ENVIRONMENT.md` 加一條規則：「任何設定或驗證步驟，先做成 `scripts/` 或 `agentctl` 子指令，文件只寫指令，不寫點選步驟」。
  2. `--with api` 範本附 `scripts/connect_openwebui.py`（呼叫 Open WebUI 的 API 新增 Tool Server，指向本專案的 OpenAPI 或 MCP），以及 `scripts/connect_mcp.py`（寫入 `.vscode/mcp.json`、Claude Code 與 Antigravity 的 MCP 設定）。
  3. 指令都要有 `--check` 或 `--dry-run`，讓 AI 先看會改什麼。
- **驗收**：新專案的 README 與規範文件裡，找不到「打開 XX 網頁 → 點 YY」這類步驟；每個步驟都有對應指令。
- **出處**：簡報 p.38 ③、2026-12-14 對話摘要。

### A2. 動工前的多角色實作計畫

- **使用者原話（2026-12-14）**：寫 implementation plan 時，先讓 UI/UX、資安、DevOps、測試等專業角色各自提出要求，再開始實作（這次的 11 種角色審核是做完才做，改得很辛苦）。
- **為什麼**：本專案在功能做完後，從 2026-12-01 到 12-08 做了 8 輪多角色審核，產出 SPEC-030～037，共修了上百項（CSP、CSRF、測試隔離、CI、無障礙、離線、技術債……）。這些如果在動工前就列成需求，很多根本不用重做（例：275 個 `style=` 事後才改成 `data-style`、20 個 Mixin 事後才改成組合）。
- **本專案用過的 11 個角色**：產品經理（PM）、系統分析（SA）、介面與體驗設計（UX/UI）、架構、前端、後端、全端、行動（手機／平板）、資料、品質保證（QA）、維運與資安（DevOps／Security）。SPEC-031 §1 有 11 個角色提出的 27 項建議，可當範例。
- **建議母版**：
  1. 新增 `docs/specs/_PLAN_TEMPLATE.md`：每個角色一節，每節固定三欄「要求」「驗收條件（Given/When/Then）」「不做什麼」；最後一節「衝突與取捨」記角色之間互相衝突的要求由使用者決定。
  2. 新增 skill（例如 `multi-role-plan`）：Agent 寫實作計畫前，依序以每個角色身分列要求，合併進規格第 3 節（需求）與第 5 節（驗收），再請使用者確認摘要才動工。
  3. 功能完成後再用同一組角色審核一輪，結果寫成新的 SPEC（像本專案的 SPEC-030～037），每項都要有編號與測試。
  4. 資安角色以 E8 的 OWASP 對照表為清單；行動角色以 D8～D10 為清單；QA 角色以 A4 的可選測試為清單。
- **驗收**：新功能的規格裡能看到每個角色的要求；審核輪產出的修正數應明顯比本專案少（本專案前期每份規格平均 3.6 個問題，見簡報 p.20）。
- **出處**：簡報 p.19、p.38 ①、SPEC-031～037。

### A3. 介面先畫再做：PPT 線框圖＋多版可點擊 HTML 原型

- **使用者原話（2026-12-14）**：「設計感」難用文字描述；先畫線框圖，連同規格交給 Agent，當作驗收對照圖。對話中也一再要求「先生成示意圖給我看，不要修改程式」。
- **為什麼**：期中版介面是 AI 的預設長相（紫色漸層、emoji 圖示、膠囊按鈕全部平鋪），期末改成有自己風格的介面，中間做了 4～5 版原型才選定（簡報 p.7）。用文字來回描述排版很慢，看圖選比較快。
- **本專案的做法**：`docs/design/` 有 `version_01_classic_triptych.html` 到 `version_05_claude_template.html` 五版可點擊原型，`mockups_gallery.html` 把它們並排、可切換 MacBook／iPad／iPhone 尺寸比較；選定的 v05 寫進 `docs/design/DESIGN.md` 與 ADR-008，之後的介面以它為準。ADR-007 規定「原型確認前不准改 `src/`」。
- **母版目前**：`docs/standards/web/taste_design.md` 有 Step 0 原型關卡，但只要求 ASCII 線框或結構圖。
- **建議母版**：
  1. 原型關卡改成兩種輸入：使用者的 PPT／圖片線框圖（放 `docs/design/wireframes/`），或 Agent 產生的 3～5 版可點擊 HTML 原型（放 `docs/design/version_NN_<名稱>.html`）。
  2. 附 `mockups_gallery.html` 範本：並排顯示所有版本、可切換三種裝置寬度、可切換日光／暗夜。
  3. 使用者選定後寫 `DESIGN.md`（配色、字型、間距、元件語彙）與 ADR，之後的 UI 驗收拿線框圖或選定版本當對照圖。
  4. 原型只用假資料、不接後端；原型確認前不改正式程式。
- **驗收**：每個有網頁的專案都有 `docs/design/` 與選定版本的 ADR；UI 相關的 PR 或任務卡附對照圖。
- **出處**：簡報 p.7、p.22、p.38 ②、ADR-007、ADR-008。

### A4. 可依需要開啟的專業測試

- **使用者原話（2026-12-14）**：模板可加入更多專業測試，依專案需要開啟：CRUD 測試（每種資料的新增／讀取／修改／刪除含權限與錯誤）、壓力／負載測試（Locust、k6）、資安掃描（Bandit、Semgrep、OWASP ZAP）、無障礙與視覺回歸（axe、Playwright 截圖比對）。
- **本專案已有的**：單元與整合（861 個）、瀏覽器端到端（F5）、按鈕與後端配對、覆蓋率與個別下限（F4）、`pip-audit` 與 `pnpm audit`（E7）、對比與鍵盤檢查（D8）。Bandit 曾手動跑過一次（ISSUE-100）。**還沒有**：CRUD 矩陣、負載測試、Semgrep、ZAP、axe、截圖比對。
- **建議母版**：在 `.agents/project.toml` 加 `[testing.optional]`，每項一個開關，`agentctl check --extra` 或 CI 的另一個 job 執行：
  - `crud`：從 OpenAPI 列出每種資源的 POST／GET／PUT／DELETE，自動產生「成功、不存在（404）、格式錯（422）、權限不足（403）、衝突（409）」五種情況的測試骨架（pytest＋`TestClient`）。
  - `load`：附 `tests/load/locustfile.py` 或 `k6` 腳本範本，只對隔離伺服器（F6）跑，報告 p95 回應時間與錯誤率，不放進每次 CI。
  - `security`：`bandit -r src`、`semgrep --config p/python`；有網頁的專案另附 OWASP ZAP baseline（對隔離伺服器跑）。
  - `a11y`：Playwright 頁面注入 axe-core，違規數為 0；本專案的 `tests/e2e/contrast_failures.js` 可當補充。
  - `visual`：Playwright `toHaveScreenshot` 或 Python 版截圖比對，三種尺寸 × 兩種模式（呼應 A6）。
- **驗收**：開關打開後，`agentctl check --extra` 會執行對應測試；關掉時不影響一般 CI 速度。
- **出處**：簡報 p.38 ④。

### A5. 和 AI 對話的固定方法

- **為什麼**：AI 最常見的錯不是寫不出來，而是「看起來好了」或誤解需求（簡報 p.23）。這些對話方法是本專案實際有效的做法。
- **方法（寫進 `MULTI_AGENT_COLLABORATION.md`）**：
  1. **先讓 AI 追問**：動工前用 `/plan`（只寫計畫不改程式）＋`/grill-me`（讓 AI 一題題追問需求），把模糊的地方問清楚。
  2. **先出圖不改程式**：介面相關的先要示意圖或原型（A3）。
  3. **在截圖上圈出問題**：回饋具體到哪個按鈕、哪個間距（例：「這個的 spacing 有問題」）。
  4. **請 AI 換角色嚴格批判**：例如「如果你是心理學＋教育＋設計師……」，讓它自己挑毛病，而不是使用者一直糾正。
  5. **一個 AI 寫計畫或 prompt，另一個執行**：再把執行紀錄貼回來，由寫計畫的那個逐條核對。
  6. **AI 的審核報告要交叉核對**：2026-12-08 有份 AI 審核報告把「早已解決」的 URL token 問題列為最高優先；交給另一個 AI 逐條對照程式碼後，只做真正需要的部分。使用者轉貼其他 Agent 的報告時，Agent 要逐條驗證，不要照單全收。
  7. **對話太長就換新對話**：先產生一段交接 prompt（目前狀態、下一步、注意事項），在新對話開工。
  8. **逐段回應引用的回覆**：使用者常引用 Agent 回答中的某幾段再追問或下指示（一則訊息裡有好幾個引用），Agent 要**逐段**回應，每段說明做了什麼、寫進哪裡；最後列出每段對應的 TEMPLATE_FEEDBACK 或 ROADMAP 編號，避免只回答最後一段。
  9. **中途加的要求不能漏**：使用者常在 Agent 工作途中補新要求（例：「logging 要符合 OWASP」「帳密全部放 .env」「確保沒有遺漏」），Agent 要當場加進工作清單、做完後在回覆中逐條交代，並照 B27 寫進 TEMPLATE_FEEDBACK。
  10. **看到奇怪的修法要追問根因**：例如 AI 用填色蓋住 Safari 側欄空隙（ISSUE-031），使用者要求「不要用填充來蒙混過關」。
- **驗收**：Agent 的交接看板與對話摘要裡能看到這些步驟被使用；母版的 `session-closeout` 可在「使用者習慣」段落提示這些方法。
- **出處**：簡報 p.21–23、附錄 B-5、2026-12-08 對話摘要。

### A6. UI 檢查固定做法

- **使用者習慣（2026-12-14）**：檢查 UI/UX 時要同時驗證桌面、平板、手機三種尺寸與日光、暗夜兩種模式，先提供實機截圖與深度問題清單，使用者確認後才動手改。
- **延續私人 repo（2026-11-15）**：網頁開發流程固定順序：設計理念對齊（`DESIGN.md`）→ 實作功能（HTTP／MCP／網頁同步）→ 三種尺寸自適應檢查 → 參考線與排版對齊 → 動畫與過渡一致性審查（同類元件一致、節奏溫和）→ `design_audit.py`＋`agentctl check`。
- **建議母版**：
  1. `taste_design.md` 加「UI 檢查流程」：固定 6 張截圖（3 尺寸 × 2 模式，建議 1440／820／390 寬），先列問題清單（每項寫位置、現況、建議），使用者確認後才改，改完再拍同樣 6 張對照。
  2. 附 `scripts/ui_snapshots.py`：對隔離伺服器（F6）用 Playwright 一次拍完 6 張存到 `DATA_DIR/screenshots/<時間>/`。
- **驗收**：UI 修改的任務卡附修改前後各 6 張截圖。
- **出處**：2026-12-14 對話摘要、私人 repo `docs/TEMPLATE_FEEDBACK.md` 2026-11-15 列。

### A7. 自動化優先、零手動、網頁路徑一律用選的

- **使用者習慣**：操作流程偏好「自動化、零手動複製貼上、不額外填寫路徑」，能直接在網頁點選或背景執行的就自動完成。例：開新學期不用按按鈕，在 Finder 建資料夾，60 秒內自動補好 01～05 分類（SPEC-028）；整本課本放進去自動切章（SPEC-042）。
- **專案規則（2026-11-25 使用者定案）**：網頁上凡是需要檔案或資料夾路徑的地方，一律提供選擇方式（下拉、清單點選、資料夾／檔案挑選器），不要求使用者手打；要新建的名稱可以輸入，但要同時列出既有選項。`tests/test_path_pickers.py` 檢查。
- **為什麼**：打錯路徑、被塞奇怪的路徑（也是資安問題，見 E4）；手動步驟使用者會忘。
- **建議母版**：
  1. `taste_design.md` 或 `web/fastapi_mcp.md` 加「路徑一律用選的」規則，附 D11 的選擇器範本與 `test_path_pickers.py` 範本（掃描 HTML 中 `type="text"` 且名稱含 path／dir／folder 的欄位就失敗）。
  2. 規格範本的「使用情境」加一問：「這個流程有沒有使用者要手動做的步驟？能不能改成自動或點選？」
- **出處**：PROJECT_RULES §2、SPEC-028、SPEC-042、ISSUE-077～079、2026-12-14 對話摘要。

### A8. 報告與簡報的寫法

- **使用者習慣（2026-12-14）**：
  - 就事論事、實話實說，避免誇飾行銷詞彙；做不到或沒做完的要寫出來（簡報 p.14、p.20、p.36 都有「誠實說明」）。
  - 每個專業名詞第一次出現時附英文全名與白話解釋（給非資工背景的人看），例如 CSP、CSRF、Mixin、WebSocket；筆記方法類名詞不用解釋。
  - 公開內容要去識別化（真實課程名稱模糊處理）；用到別人的圖只用開放授權（例：Wikimedia Commons），標註作者、授權與來源。
  - 簡報是學習紀錄，長度不限；必講頁用標題手繪螢光筆標示，保留「只看必講」模式。
  - 版面偏好結構化步驟（Step 1–4）呈現流程，跨課程延伸要清楚標註（例：ESP32 延伸為創客課程期末作品）。
- **建議母版**：新增 `docs/standards/docs/presentation.md`（或併入現有文件規範），並附 `docs/presentation/` 範本：HTML 投影片（可由 GitHub Pages 發布、匯出 PDF 到 `DATA_DIR/final-submission/`）、名詞解釋頁腳、附錄 A 名詞／B 失敗案例／C 參考做法（原本的概念 vs 我們的做法）三段結構。
- **出處**：2026-12-14 對話摘要（兩份）、`docs/presentation/index.html`。

### A9. 推送與收工的口語約定

- **約定**：
  - 使用者說「推上去」才推送；Agent 先列出未推送的 commit。直接 `git push` 會被 pre-push hook 擋，經同意後由工具放行（本專案用 `ALLOW_PUSH=1`）。
  - 使用者說「收工」代表同意更新所有文件並推送（AGENTS.md 已有）；「手工」是「收工」的輸入法錯字，同樣處理。
  - 使用者有時想自己在終端機推送與發布：Agent 準備好指令與 dry-run 即可。
  - 多個 Agent 共用同一個資料夾時：收工只提交這次對話自己改的檔案（`closeout --paths`），對方還在改的時候先等它做完、測試通過再收工（2026-12-08 第一次收工因另一個 Agent 重構到一半而中止）。
  - 跨 Agent 協作（一方幫另一方推送或發版）後，收工前先確認遠端推送狀態。
  - **「推上去」只對目前的專案有效**：其他 repo（例：已封存的私人 repo 在同一次對話中也有本機 commit）不跟著推送，要另外問；回覆時寫明「另一個 repo 還有 N 個 commit 沒推」。
  - 推送後自動等 CI 結果並回報（F3），推送前先做秘密與個資掃描並貼結果（E15）。
- **建議母版**：`AGENTS.md` §1 表格把「手工」加為「收工」的別名；`MULTI_AGENT_COLLABORATION.md` 加上「共用資料夾時的收工順序」。
- **出處**：2026-12-08、2026-12-14 對話摘要，私人 repo 對話摘要。

### A10. 整合或退役舊專案時的完整移植清單

- **使用者習慣**：整合或退役舊專案時，不只搬功能程式碼，也要一併移植核心單元測試、離線 fixtures、規格設計原則、Known Issues 與架構說明，讓之後除錯有完整依據。
- **為什麼（真實案例）**：
  - ISSUE-052：從 note-studio 搬 `adapters/gemini` 時只改了 import，字串寫死的 logger 名稱漏改。
  - ISSUE-053：只搬了筆記功能，沒搬登入服務及它的 HTTP／MCP／網頁入口與測試，結果沒有登入入口。
  - ISSUE-054 → 057：從 literature-fetch 搬「啟動時清理卡住的工作」，漏搬判斷「別的程序還在做」的程序鎖 `RunLock`，修一個 bug 造出另一個 bug（簡報附錄 B-4）。
  - ADR-011 §5、ADR-012 §5 是好的範例：逐條對照原專案的 ADR 與測試檔，寫明「已移植／刻意不移植／延後」與理由。
- **建議母版**：`legacy-migration` skill 或新增 `project-merge` 清單，每個被整合的模組逐項打勾：程式、測試、fixtures、logger 名稱與 `Refs` 編號前綴（避免和新專案的 ISSUE 編號混淆）、三個入口（HTTP／MCP／網頁）、鎖與背景工作、設定項、ADR 與 ISSUE 對照表（照 ADR-011 §5 格式）。
- **出處**：ISSUE-052～054、057、ADR-011 §5、ADR-012 §5、私人 repo 對話摘要。

### A11. 新舊專案完全分開

- **使用者習慣**：新專案資料從零開始、用不同埠號；舊專案保留為紀錄。
- **真實案例**：ISSUE-098，公開版由私人專案產生，只換了課程與個資，沒換預設資料夾名稱；兩個 clone 在同一層時，新版會讀寫舊專案的資料。SPEC-036 R5 改成公開版預設 `DATA_DIR=../../projects-data/gemini-notebook-study-studio`、登入資料夾 `~/.config/gemini-notebook-study-studio/`。
- **建議母版**：`new_project` 與 `migrate_project` 產生的 `.env.example`、`config` 預設值、登入資料夾、埠號，一律以新專案名稱命名並從 `PORTS.md` 取新埠號；`doctor` 檢查 `DATA_DIR` 與登入資料夾沒有和其他已登記專案重複。
- **出處**：ISSUE-098、SPEC-036 R5、私人 repo 對話摘要。

### A12. 依專案規模分級套用

- **為什麼**：全套流程很重，小工具照做反而拖慢（簡報 p.39「代價」）。
- **本專案整理的三級**：
  | 規模 | 要做到哪裡 |
  |---|---|
  | 週末小腳本 | 資料放程式外（DATA_DIR）、問題紀錄（ISSUE）、幾個測試 |
  | 會用幾個月 | 再加規格書、分層、交接看板、CI |
  | 要給別人用 | 全套：多角色計畫與審核（A2）、一鍵安裝與更新（G1）、公開與私人分開（E12）、資安對照（E8） |
- **建議母版**：`new_project` 加 `--tier small|medium|full`，決定預設啟用的 skills、CI 步驟、文件範本；`agentctl scan` 依 tier 檢查，不要求小專案做全套；之後可用 `agentctl upgrade-tier` 升級。
- **出處**：簡報 p.39。

## B. 流程、文件與框架工具

### B1. SDD→BDD→TDD 的追蹤工具 `spec_trace.py`

- **為什麼**：母版有 `testing/sdd_bdd_tdd.md` 規範，但沒有工具確認「每條驗收情境都有測試」。規範寫了沒人檢查就會漏（本專案 SPEC-030 以前的規格，驗收項目大多沒有對應測試）。
- **本專案的做法**（`scripts/spec_trace.py`，253 行）：
  - 規格第 5 節的驗收情境用粗體編號：`**S1** Given …，When …，Then …`。
  - 測試在函式名、docstring 或註解寫 `@spec SPEC-039 S1`（也接受 `SPEC-039 S1` 字樣）；Python 測試（`tests/`）與 JS 測試（`tests/js/*.mjs`）都算。
  - **兩級檢查**：SPEC-030 起每個情境都要有測試，缺一個就 exit 1；SPEC-030 以前、狀態為 Implemented 的規格至少要被一個測試引用（規格層級）；Draft／Approved 只回報不擋。
  - **被取代的情境不刪除**：在該行標 `**S5** [Superseded by ADR-027] …`，工具就不要求測試，並列出取代它的 ADR。
  - `--all` 也列出已覆蓋的情境。CI 每次執行；`tests/test_file_sizes_and_trace.py` 也會呼叫。
  - 不用 Cucumber：Gherkin 句型照用，但寫在規格 Markdown 裡，測試用一般 pytest／unittest，省掉「每句對一段程式」的維護（簡報 p.18 寫了這個取捨與代價：工具只確認有對應測試，不檢查測試內容和文字是否一致）。
- **建議母版**：把 `spec_trace.py` 放進 `.agents/bin/`，`agentctl check` 執行；`[project.toml]` 加 `spec_trace_enforce_from = "SPEC-001"`（新專案從第一份就逐項檢查）；`tdd-bugfix` skill 寫測試時自動加 `@spec` 標註。
- **驗收**：新專案寫一份有 S1、S2 的規格，只寫 S1 的測試，`agentctl check` 應失敗並指出 S2。
- **出處**：SPEC-031 R9、SPEC-032 R28、SPEC-037 R2、簡報 p.17–18、附錄 C-2～C-4；延續私人 repo 2026-12-02「規格追蹤分兩級」。

### B2. 規格範本補強

- **母版目前**：`docs/specs/_TEMPLATE.md` 有 6 段（目標、使用情境、需求 Must／Nice／Out of scope、介面／API、驗收標準、未決問題）。
- **建議補強**：
  1. 需求逐條編號 `R1`、`R2`…，驗收逐條編號 `S1`、`S2`…，並寫 `Given / When / Then`（B1 要用）。
  2. 「不做（Out of scope）」改成**必填**，寫不出來就寫「無」並說明原因。簡報附錄 C-4：「不做什麼」最常用來擋 AI 自己加功能。
  3. 每份規格開頭加「相關角色要求」連結（A2 的多角色計畫）。
  4. `SPECS.md` 總表的狀態要和實際一致（SPEC-032 R29：曾有 3 份規格狀態過期）；`spec_trace.py` 可順便檢查「狀態 Implemented 但有情境沒測試」。
  5. 規格完成後更新 `SPECS.md`、`ROADMAP.md`、`ARCHITECTURE.md`（2026-12-08 對話摘要的使用者習慣）。
- **出處**：簡報附錄 C-4、SPEC-032 R28–R29、2026-12-08 對話摘要。

### B3. ISSUE 範本把「防回歸」設為必填

- **為什麼**：AI 最常見的修法是把症狀蓋掉（ISSUE-031 用填色蓋住空隙），或修好一個弄壞另一個（ISSUE-054→057）。強迫寫「根本原因」與「防回歸測試」等於強迫回答「為什麼」與「怎麼確保不再發生」。
- **本專案的格式**（102 份都照這個寫）：1. 現象（含錯誤訊息）、2. 根本原因（寫到程式層級，指出檔案與函式，不能寫「AI 寫錯」）、3. 修正或規避方式（含 commit）、4. 防回歸（**寫出測試檔名與測試名**）。修正的程式碼加註解 `Refs: ISSUE-NNN`。
- **狀態規則**：🔴 未解決 → 🟡 已規避 → 🟢 已根治；根因在外部（例：OpenAlex 索引品質 ISSUE-042、Google 端行為 ISSUE-071、第三方套件 ISSUE-070）只能標「已規避」並寫明理由與觀察方式，列進 `ROADMAP.md`「要持續觀察的已知問題」。
- **建議母版**：`adr-issue-tracker` 的 `--add-issue` 要求 `--regression-test`；`project-auditor` 檢查每份「已根治」的 ISSUE 第 4 節提到的測試檔真的存在；`agentctl check` 檢查 `Refs: ISSUE-NNN` 指到的編號存在。
- **出處**：簡報附錄 B-5、C-6、C-7、`docs/known-issues/_TEMPLATE.md`。

### B4. 動工前 Spike、動手時 Dry-run、只封存不刪除

- **做法**：
  - **Spike（技術驗證）**：正式開發前先寫小程式確認最難的一步做得到。本專案第一步是「只勾一份 PDF 生成並下載」可行才開工（簡報 p.26）。
  - **Dry-run（預覽）**：改真資料前先顯示會改哪些東西，使用者同意才執行。本專案的 `consolidate`（ADR-015）、課本切割（SPEC-018）、課程改代碼（ISSUE-067）、資料匯入預覽（SPEC-036 R2）、會改資料的 MCP 工具（`confirm=False` 只回報影響範圍）都是這樣。
  - **改真資料前先備份**；有獨占需求的（整併資料）要求先停伺服器並暫停監看（ADR-015 的雙層防護：檢查伺服器埠＋鎖檔與暫停旗標）。
  - **只封存不刪除**：刪除的檔案先移到 `DATA_DIR/deleted/`，到期才清（G5）；課程只有先封存才能刪除，刪除也只刪資料庫紀錄、不動使用者資料夾（ADR-014 §4）。
- **建議母版**：`coding/data_guard.md` 加這四點；`services` 範本中會改資料的函式預設有 `dry_run: bool = True` 參數，回傳「會做什麼」的清單。
- **出處**：簡報 p.26、ADR-014、ADR-015、SPEC-016、SPEC-018、SPEC-036。

### B5. 多個 AI 同時開工的規則

- **真實案例**：2026-12-08 Antigravity 正在把 20 個 Mixin 改成組合（大型重構），同時 Claude Code 要收工跑測試，測試大量失敗，第一次收工中止；11/25 也遇過另一個 Agent 正在改同一份程式，只能先唯讀檢查（簡報附錄 B-6）。
- **規則**：同一時間只讓一個 AI 寫程式，另一個只讀；需要平行時用 git worktree 開獨立資料夾；提交時用 `--paths` 只提交自己改的檔案；收工前確認對方已完成並通過測試。
- **建議母版**：`MULTI_AGENT_COLLABORATION.md` 加這節；`agentctl task claim` 時若已有別的 Agent 的 `in_progress` 任務碰到相同路徑，提示衝突（母版 v3.6.0 已有任務互斥，可延伸到檔案層級）；`agentctl` 加 `worktree` 子指令建立並登記 worktree。
- **出處**：簡報附錄 B-6、2026-12-08 對話摘要。

### B6. 任務卡加 `deferred` 與 `waiting_user`（本專案已實作，可直接併回母版）

- **為什麼**：原本任務卡只有 open／in_progress／handed_off／done，任何沒完成的卡都會擋 `agentctl finish`。但有兩種情況不該一樣處理：使用者決定先不做（不該擋發版），以及程式做完了、在等使用者本人實機測試（該擋大版本，不該擋修 bug 的小版本）。過去只能直接改卡片 JSON 繞過，造成看板不同步（B9）。
- **本專案的改法**（和母版的 diff）：
  - `.agents/bin/agent_task.py`：`ACTIVE_STATUSES` 加 `waiting_user`、`deferred`；新增 `cmd_park(task_id, status, reason, agent)` 與子指令 `agentctl task defer TASK-NNN --reason "…"`、`agentctl task wait-user TASK-NNN --reason "…"`，會同步更新交接看板。
  - `.agents/bin/finish.py`：`blocking_statuses(level)`：open／in_progress／handed_off 一律擋；`waiting_user` 擋 minor、major 與一般完成檢查，**不擋 patch**；`deferred` 永不擋；`parked_tasks()` 在報告中列出提醒。
  - `.agents/bin/agentctl.py` 的說明文字同步。測試：`tests/test_release_gate.py`。
- **建議母版**：直接把這三個檔案的改動合併回母版（diff 約 115 行），母版 `MULTI_AGENT_COLLABORATION.md` 補上兩種狀態的使用時機。
- **出處**：SPEC-033 R4、ADR-023 §4；延續私人 repo 2026-12-02 列。

### B7. `finish --tag` 發版時同步更新 `uv.lock`（本專案已實作）

- **真實案例**：v0.1.1 發版後 CI 失敗：`finish` 只改了 `pyproject.toml` 的版本，`uv.lock` 裡記的專案版本還是舊的，CI 的 `uv sync --locked` 因此拒絕。
- **本專案的改法**：`.agents/bin/finish.py` 寫完版本檔後，若有 `uv.lock` 就執行 `uv lock --quiet` 並一起提交（約第 213 行）。`tests/test_release_gate.py` 檢查 lock 檔記的版本和 `pyproject.toml` 一致。
- **建議母版**：合併這段；Node 專案同理處理 `pnpm-lock.yaml`（如果 lock 檔記版本）。
- **出處**：`tests/test_release_gate.py` docstring（SPEC-035 release fix）。

### B8. 測試指令一律 `discover -s tests -t . -b`（本專案已實作）

- **為什麼**：
  - `-t .`（top-level 設為專案根目錄）讓 `tests` 被當成套件載入，`tests/__init__.py` 的隔離守衛（F1）才會在任何測試前執行；沒有 `-t .` 時守衛不會載入，測試可能碰到真實資料與帳號。
  - `-b`（buffer）讓測試中印出的訊息只在失敗時顯示，例如「已開啟 Chrome，請登入」這類提示不會讓人誤以為真的開了外部程式（SPEC-030 R10）。
- **本專案的改法**：`.agents/project.toml` 的 `[commands] test`；`.agents/skills/compliance-scanner/scripts/scan_compliance.py`（第 318、407 行）與 `.agents/skills/tdd-bugfix/scripts/tdd_runner.py`（第 139 行）都改成 `-t .`；`tests/test_test_isolation.py` 檢查設定裡的測試指令含 `-t .`。
- **建議母版**：三處一起改；`init_project` 產生的 `[commands] test` 預設 `uv run python -m unittest discover -s tests -t . -b -v`。
- **出處**：ADR-024、SPEC-030 R10、SPEC-034 R1；延續私人 repo 2026-12-01「測試指令預設加 -b」。

### B9. 任務卡狀態只能經 `agentctl` 改

- **為什麼（延續私人 repo 2026-11-30）**：直接改任務卡 JSON 不會同步交接看板 `LATEST.md`，`agentctl status` 會顯示過期狀態，下一個 Agent 拿到錯的資訊。
- **建議母版**：`agentctl check` 比對每張卡片的狀態與 `LATEST.md` 最後一筆紀錄，不一致就警告並提示用哪個指令修；pre-commit 擋「只改了 `.agents/tasks/*.json` 沒改看板」的提交。
- **出處**：私人 repo `docs/TEMPLATE_FEEDBACK.md` 2026-11-30 列、PROJECT_RULES「不要為了發版直接改任務卡」。

### B10. `docs/ROADMAP.md` 的「待你測試」清單

- **做法**：Agent 能自己驗證的（隔離環境、腳本、瀏覽器）就直接驗證並貼證據；需要使用者本人的（真實帳號、手機、額度、外部 App、真實事件）寫進 `docs/ROADMAP.md` §3「待你測試」：每項有步驟、預期結果、達標條件、對應的任務卡或規格。使用者問「還有什麼要做」時一併提醒。公開 repo 版本去識別化，真實細節只寫在私人的任務 checklist。
- **本專案 ROADMAP 的結構**（可當範本）：1. 發版門檻、2. 暫停中的功能（使用者決定）、3. 待你測試、4. 要持續觀察的已知問題（根因在外部）、5. 接下來的工作（每列有「類別」欄：核心／附加，B21）、6. 技術債（只減不增）、7. 已結束（完成、放棄、被取代的項目移到這裡，不刪除，B24）。
- **使用者原話（2026-11-30）**：「要我做的，先寫在一份記錄……只要我過後達標，你就要告訴我是否完成。每次我詢問還有什麼要做的時候，如果我還沒測試，你也要提醒我。」所以除了列清單，使用者回報測試結果後，**由 Agent 依達標條件判定是否完成並更新紀錄**，不是只把回報貼上去。
- **建議母版**：新專案附 `docs/ROADMAP.md` 範本（上面 5 節）；`session-closeout` 收工時更新第 3 節；`agentctl status` 開工時列出未測項目；配合 B6 的 `waiting_user` 狀態。
- **出處**：PROJECT_RULES「實機驗收用隔離環境」、`docs/ROADMAP.md`；延續私人 repo 2026-11-30「使用者測試追蹤習慣」。

### B11. 功能盤點、本機使用統計、發版前功能檢討

- **為什麼**：功能數量只增不減，介面與 AI 工具會越來越難選（本專案最後 7 頁、220 個按鈕動作、186 個 HTTP 操作、147 個 MCP 工具）。
- **本專案的做法**：
  - `scripts/feature_inventory.py` 從程式本身產生 `docs/product/FEATURE_INVENTORY.md`：MCP 工具（標出屬於 `study` 精簡工具組的）、HTTP 操作依 tag 分組、網頁頁面、工作台項目、頁面動作，附數量；`--check` 過期就失敗，CI 執行。
  - 本機使用統計（SPEC-031 R22）：記錄每個 `data-on-*` 動作與頁面切換次數，只存在本機 SQLite、不含內容，分頁關閉時也送出（SPEC-036 R10）。
  - `scripts/usage_review.py --days 28`：列出這段期間 0 次使用的功能。發版前跑一次，依「去留規則」交給使用者決定（90 天 0 次且沒有 MCP／HTTP 使用者 → 移除候選；兩個入口做同一件事 → 合併；會改資料的 MCP 工具 → 保留但要 confirm）。網頁累積 30 天後提示「這些功能 30 天沒用過，要收進進階工具嗎？」，由使用者決定，不自動隱藏（SPEC-031 R29）。
  - 每次發版在 CHANGELOG 寫功能數量與上一版的差。
- **建議母版**：`--with api` 範本附這兩支腳本與去留規則範本；`agentctl finish` 提醒跑 `usage_review`。
- **出處**：SPEC-031 R22、R29、SPEC-032 R27、SPEC-033 R12、SPEC-036 R10。

### B12. `docs/architecture/GLOSSARY.md` 術語對照表

- **做法**：分「產品與外部服務」「業務資料」「資料夾」「工程」四段，中英對照並寫本專案的意思（例：課程、講次、產出、profile、DATA_DIR、scratch、NEEDS_REVIEW）。新的 Agent 接手時先讀，避免同一個東西有三種叫法（本專案曾因課程代碼三種規則不一致出 bug，ISSUE-058）。
- **建議母版**：新專案附 `GLOSSARY.md` 範本，`AGENTS.md` §3 的文件地圖加一列。
- **出處**：SPEC-031 R27、ISSUE-058。

### B13. 發版與 GitHub Release

- **本專案的流程**：`agentctl finish --tag`（依 CHANGELOG 自動判斷升版幅度、寫版本、`uv lock`、建標籤）→ 使用者同意後推送 main 與標籤 → `python3 scripts/release_tag.py notes vX.Y.Z > notes.md && gh release create vX.Y.Z --notes-file notes.md`。`scripts/release_tag.py latest` 依語意版本排序取最新標籤（忽略預覽版）；`update.sh` 預設快轉到最新標籤，所以標籤推上去使用者才拿得到。
- **建議母版**：把 `release_tag.py` 放進框架，`agentctl finish --tag` 完成後印出上面兩行指令；`agentctl release-notes vX.Y.Z` 包裝成子指令。
- **出處**：SPEC-034 R4、ADR-024、ADR-027。

### B14. 把 `design-psychology-master` skill 收進母版

- **現況**：本專案 `.agents/skills/design-psychology-master/`（`SKILL.md`＋`scripts/design_audit.py`）是母版沒有的 skill，`catalog.json` 與 `project.toml` 的 `[skills] enabled` 都登記了。它結合認知心理學（Gestalt、認知負荷、情感設計、Fogg B=MAP、雙碼理論）與視覺設計（8pt 網格、60-30-10 配色、字級階層、WCAG AA/AAA），以設計師與心理學家雙角色審查介面；ISSUE-026 的 RWD 驗收用到它。
- **建議母版**：收進母版 skills，tier 設為 `web`（有網頁的專案才啟用），和 `frontend-design` 的分工寫清楚（前者偏認知與教材排版，後者偏實作與去 AI 味）。
- **出處**：`.agents/skills/catalog.json`、ADR-007、ISSUE-026。

### B15. code-review-guard 的「刪除註解」誤判

- **延續私人 repo（2026-11-25、2026-12-01）**：
  1. `removed_comment_issues()` 只看被刪的行是否以 `#`、`//`、`"""`、`/*`、`*` 開頭，不分檔案類型：改 CSS 時刪掉 `#confirmOverlay {` 這類 id 選擇器、改 Markdown 時刪掉 `#` 標題，都被當成刪除註解。
  2. 拆檔搬移程式時，同一段註解原樣出現在新檔也被算成刪除（一次 1017 行中有 1006 行是搬移）。
- **建議母版**：
  1. 依副檔名判斷註解語法：`.py` → `#`、`"""`；`.js`／`.ts`／`.mjs` → `//`、`/* */`；`.css` → 只認 `/* */`（`#id` 是選擇器）；`.html` → 只認 `<!-- -->`；`.md` 不檢查（`#` 是標題、`*` 是清單）。
  2. 計算時扣掉在同一個 diff 中被原樣加回的註解行（拆檔搬移）；未追蹤的新檔也要算進來（先 `git add -N` 或讀 `git status`），否則搬到新檔的註解看起來像被刪掉。
- **出處**：私人 repo `docs/TEMPLATE_FEEDBACK.md` 2026-11-25、2026-12-01 列。


### B16. `collect_feedback.py` 認得「已整合」狀態

- **為什麼**：一個專案的建議被另一個專案整合後（例：本次把 notebooklm-batch-studio 的 33 列整合進本檔），舊的那幾列既不是「已採用」也不是「不採用」。母版的 `services/feedback.py` 只把 `CLOSED_STATUSES = {"已採用", "不採用", "adopted", "rejected", "done"}` 開頭的狀態當成已處理，其他一律算待決定，所以收集結果會同時出現舊列和本檔的新列，看起來像重複。
- **建議母版**：
  1. 狀態規則加第四種：`已整合（移至 <專案> <編號>）`，表示「內容已併入另一份建議，以那份為準」。
  2. `CLOSED_STATUSES` 加入 `已整合`、`merged`；`collect_feedback.py --all` 仍列出它們，方便查證。
  3. 各專案 `TEMPLATE_FEEDBACK.md` 開頭的狀態說明同步更新。
- **出處**：本次整合（2026-12-14），`01 project_template/src/project_template/services/feedback.py` 第 33 行。


### B17. 規範文件盤點：補齊 OWASP、Twelve-Factor、CRUD、設計模式、可觀察性

- **回答「docs 裡需要的文件都補齊了嗎」**：**沒有**。2026-12-14 盤點：
  - 本專案的 `docs/standards/` 除了 `PROJECT_RULES.md` 以外，和母版**一字不差**（由 `agentctl update` 同步）。所以通用規範要在**母版**補，再同步到各專案；不在專案裡直接改，否則下次更新會被蓋掉。
  - **已有，但精簡**：SOLID、DRY／SSOT、FP／OOP、Atomic（函式、狀態、commit）在 `coding/principles.md`（全檔 57 行）；組合優於繼承、依賴反轉在 `CODING_PRINCIPLES.md`；logging 規範在 `CODING_PRINCIPLES.md` §0.4（寫得完整，但沒有心跳、進度與卡住偵測）。
  - **完全沒有**：OWASP、Twelve-Factor、CRUD、設計模式（轉接器、儲存庫、組合根、工作佇列、冪等鍵）、執行狀態可觀察性。冪等只在 `architecture/layers.md` 提一句。
- **建議母版新增或擴充的檔案**（內容已寫在本檔，可直接搬）：
  | 檔案 | 內容在本檔 |
  |---|---|
  | `docs/standards/security/owasp_top10.md`（新） | E8 |
  | `docs/standards/security/day_one.md`（新） | E11 |
  | `docs/standards/security/prompt_injection.md`（新） | E6 |
  | `docs/standards/coding/browser_automation.md`（新） | E13 |
  | `docs/standards/architecture/twelve_factor.md`（新） | E9 |
  | `docs/standards/architecture/access_modes.md`（新） | E14 |
  | `docs/standards/coding/crud.md`（新） | C18 |
  | `docs/standards/coding/patterns.md`（新） | C19 |
  | `docs/standards/coding/observability.md`（新，或擴充 `CODING_PRINCIPLES.md` §0.4；含 OWASP log 規格） | C17 |
  | `docs/standards/coding/external_services.md`（新） | C7 |
  | `coding/principles.md` 的 Atomic 一節（擴充） | C11：原子寫入、跨程序檔案鎖、工作程序鎖三者的差別 |
  | `coding/data_guard.md`（擴充） | B4：Spike、Dry-run、只封存不刪除 |
- **同時要做**：`docs/standards/STANDARDS.md` 總目錄與 `AGENTS.md` §4「依任務載入」表加上新檔（例：做登入功能時載入 `access_modes.md` 與 `owasp_top10.md`；寫 API 時載入 `crud.md`）；`compliance-scanner` 檢查專案的 `ARCHITECTURE.md` 有沒有填 OWASP 與 Twelve-Factor 對照。
- **出處**：使用者詢問（2026-12-14）；`cmp` 比對本專案與母版的 `docs/standards/`。


### B18. graphify 要「用」而不只是「更新」

- **使用者要求（2026-12-14）**：我們似乎忘了 graphify 這個功能，這個也要寫入，不然每次忘記。
- **現況**：
  - **更新是自動的**：`.agents/hooks/` 的 `post-commit`、`post-merge`、`post-checkout` 會在背景執行 `graphify-refresh.sh`（只重新解析程式結構，不花 token），`closeout` 也會更新。本專案目前的圖譜：14,045 個節點、31,863 條關係、692 個群組，最後建於 commit `9b5d497`。
  - **但沒有規則要求「用」它**：`AGENTS.md` 的核心規則與 §4「依任務載入」表都沒提 graphify；只有 `architecture/workflow_parity.md` 提到「開大檔前先查 `GRAPH_REPORT.md`」，而那份只在討論架構時才載入。結果是 Agent 找功能、評估影響範圍時仍用 grep 一個個讀檔（這次整理 feedback 的對話也一樣沒用到）。
  - `GRAPH_REPORT.md` 有 143 KB，整份讀太大，應該用查詢指令。
  - 文件、圖片等非程式檔的改動，git hook 不會更新到圖譜，要在 AI 工具裡跑 `/graphify --update`。
- **建議母版**：
  1. **核心規則加一條**：「找功能在哪、回答架構問題、修改前評估影響範圍時，先查圖譜，再讀檔」。指令：`graphify query "<問題>" --budget 1500`（廣泛找相關節點）、`graphify path "<A>" "<B>"`（兩個東西怎麼連在一起）、`graphify explain "<名稱>"`（某個函式或模組的白話說明與誰用到它）。查到後只讀需要的檔案與行號。
  2. **AGENTS.md §1 指令表加列**：「這個功能在哪」「改這個會影響什麼」「整體架構長怎樣」→ `python3 scripts/agentctl.py graph query/path/explain ...`（包裝 graphify，Agent 不用記指令）。
  3. **新鮮度檢查**：`agentctl status` 開工時比對圖譜的建立 commit 與目前 HEAD，落後就提示；`graphify-out/.hook.log` 有失敗就顯示。文件有改動時，`closeout` 提示跑一次 `/graphify --update`。
  4. **用 CLI 還是 MCP**（使用者詢問，2026-12-14）：**以 CLI 為主，MCP 選用**。理由：
     - Claude Code、Antigravity 都能直接執行終端機指令，CLI 不用另外啟動常駐服務、不用在每個工具註冊，換工具也一樣能用；git hook 本來就是用 CLI 更新圖譜。
     - CLI 可以用 `--budget` 控制回傳長度，輸出也能直接寫進計畫或交接紀錄；MCP 的工具說明會一直佔用 Agent 的對話空間，工具一多就變慢、容易選錯（本專案因此做了 MCP 精簡工具組，C14）。
     - 「每次忘記」的問題靠 MCP 解決不了，要靠規則（第 1、2 點）與開工時自動提示（第 3 點、B23）。
     - **MCP 適合的情況**：Agent 不能執行終端機指令時（例如 Open WebUI 的本機模型、只有聊天介面的工具），或要讓本機模型查專案結構時，再用 `graphify serve` 啟動並註冊（G4、A1）。
     - 所以母版做法是：`agentctl graph query/path/explain` 包裝 CLI 作為標準入口；MCP 設定放在 `agentctl sync` 的可選項目，預設不註冊。
  5. **規劃時也用**：多角色計畫（A2）與實作計畫（B19）的「影響範圍」一節，由 `graphify path／explain` 的結果填寫，而不是憑記憶。
- **驗收**：新對話中問「X 功能在哪」，Agent 第一步是查圖譜；`agentctl status` 能顯示圖譜是否過期。
- **出處**：使用者要求（2026-12-14）；`.agents/hooks/graphify-refresh.sh`、`graphify-out/GRAPH_REPORT.md`、`docs/standards/architecture/workflow_parity.md`、`~/.claude/skills/graphify/SKILL.md`。

### B19. 實作計畫進版本控制：每版都存、附心智圖；TODO 與 walkthrough 的定位

- **使用者要求（2026-12-14）**：implementation plan 要有心智圖，方便從心智圖糾錯；每一個版本都要記錄，不然要溯源很難；之前的 TODO、walkthrough 文件現在還需要嗎？
- **現況與問題**：
  - 實作計畫、TODO（`task.md`）、walkthrough 是 Antigravity 與 Claude Code 自己產生的，存在工具的暫存資料夾（`~/.gemini/antigravity/brain/<對話 id>/`、`~/.claude/plans/`），**不在專案裡、沒有進 git**。Antigravity 的資料夾目前有 172 個對話，跟其他專案（ESP32、點名系統…）混在一起；屬於本專案的只找得到 8 份，而且同一個對話裡修改計畫會直接覆蓋舊版。
  - 專案裡留下的是規格（SPEC，「要做什麼」）、ADR（「為什麼這樣選」）、任務卡與交接看板（「做到哪」），但**「打算怎麼做」的計畫與「實際做了什麼、怎麼驗證」的紀錄都沒有留在 repo**，要溯源某個做法時只能翻對話逐字稿。
- **建議：`docs/plans/` 每個計畫一個資料夾，每版一個檔案**：
  - 位置：`docs/plans/PLAN-NNN-<slug>/`，裡面放 `v1.md`、`v2.md`……（**已核准的版本不再修改**，改計畫就新增下一版）、`walkthrough.md`（或每版 `walkthrough-vN.md`），以及 `README.md`（目前版本、狀態 draft／approved／done／superseded、對應的 SPEC、TASK、ADR，每版改了什麼與原因）。
  - 每版開頭寫：版本、日期、作者（使用者／哪個 Agent）、**和上一版差在哪、為什麼改**（例：「使用者在心智圖指出 C 分支漏了手機版」）。
  - 規則：Agent 在工具裡寫好計畫、使用者核准後，**立刻存成 `docs/plans/` 的新版本再動工**；之後計畫有變也一樣。`agentctl plan new "<標題>"`、`agentctl plan revise PLAN-NNN --reason "…"` 自動編號、複製上一版、更新 README。
- **計畫範本（每版都有）**：
  1. 目標與不做什麼（連到 SPEC）。
  2. **心智圖**：用 Mermaid 的 `mindmap` 畫出整個計畫：中心是目標，第一層是模組或步驟，第二層是要改的檔案、要新增的測試、風險。放在 Markdown 的 ```` ```mermaid ```` 區塊，GitHub、VS Code、Obsidian 都能直接顯示；本專案已有 Markmap 心智圖檢視器，也能用來看。使用者看圖比看長篇文字容易發現漏掉的分支或放錯位置的步驟，**在圖上糾錯後再改文字**。
  3. 多角色要求摘要（A2）。
  4. 影響範圍（由 graphify 查出，B18）。
  5. 步驟（每步要改的檔案、對應的驗收情境 S 編號）。
  6. 風險與回退方式。
  7. 驗收方式（哪些測試、哪些要使用者本人測，B10）。
- **TODO 還需要嗎**：**不需要另外的 `task.md`**。「待辦」已有正式的位置：任務卡（`.agents/tasks/TASK-NNN.json`＋`TASK-NNN-checklist.md`）負責單一工作的步驟，`docs/ROADMAP.md` 負責全專案的待辦、暫停與待你測試（B10），交接看板負責「做到哪」。Agent 工具自己的 TODO 清單只當當下的工作提示，不另外存檔，避免兩份待辦不一致。
- **walkthrough 還需要嗎**：**需要，但要進 repo**。它是「實作完成後的驗收紀錄」：改了哪些檔案、跑了哪些測試與輸出、截圖放在哪（`DATA_DIR/screenshots/…`）、使用者確認了什麼。這正是核心規則 2「出示執行證據」的落地，也是之後溯源最有用的文件。存在對應計畫資料夾的 `walkthrough.md`，任務卡與 CHANGELOG 連過去。
- **四種文件的分工**：SPEC 寫「要做什麼、怎麼驗收」；PLAN 寫「打算怎麼做」（每版保留）；TASK 寫「做到哪」；WALKTHROUGH 寫「實際做了什麼、證據是什麼」；ADR 寫「為什麼選這個做法」。
- **建議母版**：新增 `docs/plans/` 與 `_TEMPLATE/`（`v1.md` 含 mermaid 心智圖骨架、`walkthrough.md`、`README.md`）；`agentctl plan` 子指令；`MULTI_AGENT_COLLABORATION.md` 寫明「工具裡的計畫核准後要存進 `docs/plans/`」；`project-auditor` 檢查每個 done 的任務卡都連到一份計畫與 walkthrough；`AGENTS.md` §3 文件地圖加列。
- **出處**：使用者要求（2026-12-14）；`~/.gemini/antigravity/brain/` 與 `~/.claude/plans/` 盤點。

### B20. BDD 要不要改用 Gherkin 檔＋Cucumber

- **使用者詢問（2026-12-14）**：BDD 還需要 Gherkin 和 Cucumber 嗎？會不會比較好？
- **兩種做法的比較**：
  - **本專案現在的做法**：Given/When/Then 直接寫在規格第 5 節（S1、S2…），測試用一般 unittest／pytest 寫並標 `@spec SPEC-NNN Sx`，`spec_trace.py` 確認每條情境都有測試（B1）。好處：規格與驗收在同一份文件，人和 AI 都好讀；不用維護「每句話對一段程式」的步驟定義。代價：情境文字本身不會被執行，`spec_trace` 只確認「有對應測試」，不檢查測試內容和文字是否一致。
  - **Gherkin `.feature` 檔＋執行工具**（Cucumber；Python 是 behave 或 pytest-bdd）：好處：情境文字就是測試，文字改了測試就會跟著失敗，不會脫節；非工程師也能讀、能改情境。代價：每一句都要寫步驟定義（用正規表示式或樣板對應到程式），句子一多、措辭一變就要改對應；多一套工具與檔案；本專案的測試是 unittest，pytest-bdd 需要改用 pytest。
- **結論（建議）**：
  1. **預設不改用 Cucumber**。本專案的使用情境是一個人＋AI，讀規格的只有使用者與 Agent，不需要讓非工程師執行情境；步驟定義的維護成本高於好處。
  2. **補上目前做法的缺口**：在 code-review 或 `spec_trace --review` 加一步「AI 對照情境文字與測試內容」，檢查 Given／When／Then 的每個條件在測試裡都有被設定或斷言，不一致就提出；情境文字改了，相關測試要一起更新（`spec_trace` 可比對規格檔與測試檔的修改時間或 commit 提醒）。
  3. **選用**：真正跨多個頁面、對使用者最重要的流程（例：SPEC-010 的端到端八個階段、加入課程到產出完成），可以用 pytest-bdd 寫成 `.feature`，搭配 Playwright 執行，當成「可執行的驗收文件」。數量控制在 10 個以內。
  4. 規格裡的情境句型照用 Gherkin 關鍵字（Given／When／Then／And／But），將來要轉成 `.feature` 也很容易。
- **建議母版**：`testing/sdd_bdd_tdd.md` 寫明上面的取捨與選用條件；`spec_trace.py` 加 `--review` 模式產生「情境 vs 測試」對照清單給 AI 審查；`--with web` 時可選加 pytest-bdd 範例。
- **出處**：使用者詢問（2026-12-14）、簡報 p.18、附錄 C-2、C-3。

### B21. 「完整專案」的完成定義（Definition of Done）

- **使用者詢問（2026-12-14）**：接下來這個專題要繼續完成的工作，是不是表示一個完整的專案也要有這些功能？
- **回答**：**全部都記錄在 ROADMAP，只是用「類別」欄區分**（使用者確認，2026-12-14）：「核心」是任何完整專案都該有的能力，「附加」是只屬於這個專案的功能。不因為是附加就不記，否則之後想做時沒有紀錄可查。本專案接下來的工作（`docs/ROADMAP.md` 與簡報 p.36–38）中：
  - **附加（只屬於本專案）**：#5 Obsidian 標籤實測、SPEC-024 只記錄的課程連結既有筆記本（使用者暫停）、SPEC-025 R4 講義與課本並用、本機模型批改簡答題、全班錯題統計、ESP32 桌面裝置。
  - **核心（完整專案都該有）**：#24 發版前的功能檢討（B11）；把個人習慣改成可設定（分類名稱、學期與課號格式，簡報 p.36「要給別人用，下一步要把分類、學期與課號格式改成可設定」）；CI 紅燈要有人看（F3）；以及這次整理的可觀察性（C17）、三種存取模式（E14）、計畫與 walkthrough 進 repo（B19）。這些本專案是做到後期才補，下一個專案應該一開始就有。
- **完成定義清單**（依 A12 的規模分級；「要給別人用」的專案全部都要，「會用幾個月」的至少前 8 項）：
  1. **三個入口**：主要功能都有網頁、HTTP、MCP（核心規則 13），改資料的 MCP 工具有 confirm。
  2. **一鍵安裝與更新**：`install.sh`、`update.sh`、回到前一版的步驟與演練（G1、C10）。
  3. **資料**：資料在 DATA_DIR、備份與還原指令、資料保留政策（G5）；要給別人用時加完整匯出／匯入（C12）。
  4. **第一次使用**：空白安裝、未登入時每頁都有說明與下一步（D7）。
  5. **可觀察性**：log、心跳、進度、卡住偵測、看得到 log 的地方（C17）。
  6. **測試與 CI**：隔離守衛、單元與整合、端到端、覆蓋率門檻、規格追蹤、CI 綠燈且推送後有人看（F1～F5、B1、F3）。
  7. **資安**：開工第一天清單、OWASP 對照（E11、E8）、依使用情境選存取模式（E14）。
  8. **文件**：README 數字與程式一致（F8）、ROADMAP 與待你測試（B10）、ADR、ISSUE、SPEC、PLAN 與 walkthrough（B19）、GLOSSARY（B12）。
  9. **給別人用**：個人習慣改成設定值（資料夾分類、命名格式、語言），不寫死；跨平台說明（哪些只支援 macOS）；SECURITY.md、LICENSE、去識別化（E10、E12）。
  10. **介面**：三種尺寸與深淺模式、無障礙基本要求（A6、D8）；行動裝置需要時加 PWA 與離線（D10）。
  11. **發版**：版本標籤、CHANGELOG、GitHub Release、發版前功能檢討（B13、B11）。
- **ROADMAP 的記法**：待辦表格加「類別」欄（核心／附加）；核心項目對應上面 11 類之一，附加項目寫屬於哪個功能或規格。本專案的 ROADMAP 已照這個方式更新（2026-12-14，第 5 節）。
- **建議母版**：`agentctl finish` 已有驗收清單，改成依專案的規模分級逐項檢查上面 11 類（能自動檢查的自動檢查，例如 CI 狀態、README 數字、install／update 存在；不能的列成要使用者勾選的項目）；`new_project` 結束時印出這份清單，讓一開始就知道終點長什麼樣。
- **出處**：使用者詢問（2026-12-14）、`docs/ROADMAP.md`、簡報 p.14、p.36–39。


### B22. 不同 Agent 工具的外掛、skills、MCP 要對齊

- **使用者詢問（2026-12-14）**：Antigravity 有的 plugins，Claude 會不會有？如果沒有，Antigravity 在用，但是 Claude 卻不知道。
- **2026-12-14 盤點結果**（只看名稱，沒有讀任何憑證或設定內容）：
  - **Antigravity 外掛**（`~/.gemini/antigravity/plugin_data/`）：`chrome-devtools-plugin`、`modern-web-guidance-plugin`、`superpowers`、`swarm`；內建 skills（`builtin/skills/`）多半是 Antigravity 自己的功能（swarm、workflow、UI 外掛）。
  - **Antigravity 的 MCP**（`~/.gemini/antigravity-cli/mcp/`）：`note-studio`（約 60 個工具）、`video-studio`（14 個）、`agent-made`；**沒有本專案（notebooklm-batch-studio）的 MCP**。
  - **Claude**（`~/.claude/skills/`）：superpowers 的各個 skill（brainstorming、test-driven-development、writing-plans、systematic-debugging…）、母版框架 skills（adr-issue-tracker、code-review-guard、session-closeout…）、`graphify`、`frontend-design`、`legacy-migration`；本專案的 MCP 已接上；**沒有 note-studio、video-studio 的 MCP**。
- **逐項對比**（使用者要求直接註明對比，2026-12-14；「Claude」指 Claude Code 與 Claude 桌面 App）：
  | 能力 | Antigravity | Claude 的對等做法與差異 |
  |---|---|---|
  | 操作與檢查瀏覽器 | `chrome-devtools` 外掛 | **能力對等、名稱不同**：桌面 App 內建瀏覽器（讀頁面文字、console、網路請求、截圖、點擊）與 Claude in Chrome（使用者自己的 Chrome） |
  | 網頁開發指引 | `modern-web-guidance` 外掛 | **沒有外掛**：讀母版整理的 `docs/standards/web/modern_web_guidance.md`（依 §4 載入）；外掛更新時文件不會跟著更新，要重新比對 |
  | 多個 Agent 平行工作 | `swarm`（內建外掛與 skills） | **做法不同**：子代理（subagent）或另開工作階段，結果回報給主對話 |
  | 開發流程 skills（TDD、寫計畫、除錯、code review） | `superpowers` 外掛 | **兩邊都有**：`~/.claude/skills/` 裡的 superpowers skills；版本可能不同，要比對 |
  | 母版框架 skills（adr-issue-tracker、code-review-guard、session-closeout…） | 經 `GEMINI.md` 入口與專案 `.agents/skills/` | **兩邊都有**：`~/.claude/skills/` 與專案 `.agents/skills/` |
  | 知識圖譜（graphify） | 經 CLI 與 git hook | **兩邊都有**：CLI、git hook、`/graphify` skill（B18） |
  | note-studio、video-studio 的 MCP | 有（`antigravity-cli/mcp/`） | **沒有**：要在 Claude 註冊（`agentctl sync`） |
  | 本專案（notebooklm-batch-studio）的 MCP | **沒有** | 有：要在 Antigravity 註冊 |
  | Antigravity 專屬功能（工作流程、產生式 UI、外掛管理等內建 skills） | 有 | 無對應，也不需要；交接時不要假設對方能用 |
- **怎麼讀這張表**：「能力對等、名稱不同」的寫清楚各自用什麼即可；「沒有外掛」的把知識落成文件；MCP 不對稱的用 `agentctl sync` 兩邊都註冊。
- **建議母版**：
  1. **能力對照表**：把上面這張逐項對比表放進 `AGENTS.md` §2.5（Agent 分工），由 `agentctl doctor --agents` 依實際安裝狀況自動更新：瀏覽器檢查、平行工作、網頁指引、TDD 流程、圖譜查詢、各專案 MCP，每格寫該工具用哪個外掛或內建功能；交接時看這張表就知道對方有沒有同樣的能力。
  2. **`agentctl doctor --agents`**：讀各工具的安裝位置（Antigravity 的 `plugin_data/`、`antigravity-cli/mcp/`；Claude 的 `~/.claude/skills/`、`~/.claude/plugins/`、專案的 `.mcp.json`；VS Code 的 `.vscode/mcp.json`），**只讀名稱與版本**，列出「A 有、B 沒有」的差異，並提示怎麼補。
  3. **MCP 一次註冊到所有工具**：`agentctl sync` 除了產生 `CLAUDE.md`、`GEMINI.md` 等入口檔，也把本專案的 MCP 寫進 Claude Code（`.mcp.json`）、Antigravity（`antigravity-cli/mcp/` 或其設定）、VS Code（`.vscode/mcp.json`）（G4）。
  4. **外掛提供的「知識」要落成文件**：像 modern-web-guidance 這種主要提供規則與知識的外掛，把核心規則整理進 `docs/standards/`（母版已對它這樣做），並記下來源版本；外掛更新時 `agentctl doctor --agents` 提示重新比對。只提供「操作能力」的外掛（chrome-devtools、swarm），在對照表寫明另一個工具的對等做法即可。
  5. 交接看板記錄「這次用了哪些外掛或 MCP 工具」，下一個 Agent 沒有時可以先看到。
- **出處**：使用者詢問（2026-12-14）；`~/.gemini/antigravity/plugin_data/`、`~/.gemini/antigravity/builtin/`、`~/.gemini/antigravity-cli/mcp/`、`~/.claude/skills/` 盤點；`docs/standards/web/modern_web_guidance.md`。

### B23. 每次開發自動維護 ROADMAP、任務卡、計畫，不靠使用者提問

- **使用者要求（2026-12-14）**：是不是每一次的開發，都要有 roadmap、to do 之類的？不然每次我都要提問，或者要 Agent 生成 md 檔案，變成每次我都要檢查對話；若請 Agent 檢查，可能會丟三落四。
- **回答**：是，而且應該是 **Agent 自動做、工具自動檢查**，不是使用者記得去問。檔案本身母版大多已經有（ROADMAP、任務卡、交接看板），問題在「沒有被持續更新」：
  - 本專案的 `docs/ROADMAP.md` 標頭寫「最後更新：2026-12-08（v0.1.5）」，但表格裡已有 2026-12-14 完成的項目，代表內容有人改、標頭沒人改；第 1 節還寫「v0.2 要等 #12、#13、#15」，實際上 v0.2.0 已經發布。
  - AGENTS.md 規定「新工作 → `agentctl task create`」，但它是靠使用者說出「新工作」這個詞才觸發；這次整理 feedback 的對話做了 9 個 commit，卻沒有建立任何任務卡。
  - 計畫、TODO、walkthrough 留在工具暫存資料夾（B19）。
- **建議（寫進 AGENTS.md 核心規則，並由工具強制）**：
  1. **任何會改檔案的請求，Agent 自動建立或接手任務卡**，不等使用者說「新工作」；任務卡連到 SPEC／PLAN。
  2. **每完成一步就更新**：任務卡 checklist 打勾；需要使用者本人測的，立刻加進 ROADMAP「待你測試」（B10）；發現但這次不做的事，立刻加進 ROADMAP「待辦」並寫來源（哪次對話、哪個 commit）。
  3. **開工自動顯示**：`agentctl status` 列出 ROADMAP 的未完成項目、待你測試、進行中的任務卡、圖譜與 CI 狀態（B18、F3）。用 Claude Code 的 SessionStart hook（以及其他工具的對應機制）**自動執行**，Agent 不用記得跑。
  4. **收工自動比對，抓丟三落四**：`closeout` 把這次對話摘要的「下一步」「使用者提到但沒做」與 ROADMAP、任務卡比對，**沒有對應項目的逐條列出**請 Agent 補上；檢查 ROADMAP 的「最後更新」日期與版本是否和實際一致；有改程式卻沒有任何任務卡或 CHANGELOG 項目時警告。
  5. **`project-auditor` 定期總檢**：掃描所有對話摘要的「下一步」與「使用者要求」，找出沒有落到 ROADMAP、任務卡、SPEC 或 TEMPLATE_FEEDBACK 的項目。
  6. **全部都記，分類別**：不論大小、是不是只屬於這個專案，都進 ROADMAP，用「類別」欄區分核心與附加（B21）；暫停的寫誰決定、何時決定。
  7. **使用者只要看一個地方**：`docs/ROADMAP.md`（或 `agentctl status` 的輸出）就知道全部待辦、待測、暫停與已完成，不需要翻對話。
- **驗收**：新對話開始時不用提問就看到待辦；收工時若對話裡提到的事沒進 ROADMAP，closeout 會列出來；ROADMAP 標頭日期與版本永遠是最新。
- **出處**：使用者要求（2026-12-14）；`docs/ROADMAP.md`（標頭過期）；本次對話未建立任務卡的實例；B10、B19。


### B24. 持續更新的文件（ROADMAP 等）怎麼防誤刪、怎麼處理放棄與改用新方法

- **使用者詢問（2026-12-14）**：ROADMAP 之類的 md 文件在整個對話可能會不斷更新，要怎麼做比較好？怕更新的時候誤刪，或者我們放棄了、改用新的方法。這些矛盾要怎麼處理？
- **會出問題的地方**：
  1. **誤刪**：Agent 更新時常把整份文件重寫，順手刪掉或改寫沒打算動的項目（本次對話中，我覆蓋 TEMPLATE_FEEDBACK 時就曾把另一個 session 寫的 5 條蓋掉，靠 git 才救回）。
  2. **放棄或改用新方法時直接刪掉**：之後再看，不知道曾經考慮過、為什麼不做，可能又重做一次。
  3. **矛盾**：舊的待辦還寫著用 A 方法，新的決定已改用 B，兩份文件說法不同，下一個 Agent 不知道該信哪個。
- **建議規則**（套用到 ROADMAP、任務卡、TEMPLATE_FEEDBACK、規格的驗收情境、PLAN；和 ADR 的「不改舊紀錄、新紀錄標取代」同一個精神）：
  1. **每個項目有固定編號**（ROADMAP 用 `R-NN`，待你測試用 `#NN`），編號永不重用；文件之間用編號互相引用，不用「第幾列」。
  2. **不刪除，只改狀態**。狀態只有：待辦、進行中、完成、暫停、**放棄**、**被取代**。
     - 放棄：寫日期、誰決定、原因（例：「2026-11-25 使用者決定，耗額度與 token」）。
     - 被取代：寫取代它的編號或 ADR（例：「被 R-12 取代，見 ADR-030」），被取代的那列保留原文。
  3. **結束的項目移到「已結束」區**，不從文件消失：完成、放棄、被取代的項目，過了一個版本就從上面的待辦表搬到文件最後的「已結束」區（或 `ROADMAP-archive.md`），保留原文與結束原因。這樣上面的表永遠只有還要處理的事，下面查得到歷史。
  4. **只做小範圍修改，不整份重寫**：改一列就只改那一列（用編輯工具的局部取代）；要大改結構時，先列出會動到哪些項目，經使用者同意。
  5. **工具防誤刪**：
     - pre-commit 檢查：這次提交後，文件中的項目編號集合不能變少（項目只能從待辦區搬到已結束區，編號仍在）；變少就擋下並列出不見的編號。
     - 和 code-review-guard 的「刪除了既有註解」警告同樣做法：一次刪掉超過 N 行就警告。
     - 每次更新後立刻小步 commit，`git log -p docs/ROADMAP.md` 隨時能找回任何一版。
     - 長期建議：像功能盤點（B11）一樣，項目存成結構化資料（例：`.agents/roadmap/R-NN.json`，和任務卡同一套），`ROADMAP.md` 由 `agentctl roadmap render` 產生；新增、改狀態只能用 `agentctl roadmap add／set-status／supersede`，Agent 就不會手動重寫整份檔案。
  6. **矛盾的處理順序**：
     - **決策以 ADR 為準**：改用新方法時，先寫新的 ADR，標「取代 ADR-xxx」，舊 ADR 狀態改成「Superseded by ADR-yyy」（本專案 ADR-025 → ADR-027 就是這樣做的）。
     - **再更新所有引用舊決策的地方**：ROADMAP 項目標「被取代」、規格的驗收情境標 `[Superseded by ADR-yyy]`（B1 的 `spec_trace` 已支援）、PLAN 新增一版（B19）、PROJECT_RULES 改寫並註明依據。
     - **工具找矛盾**：`project-auditor` 列出「還在待辦或進行中、卻引用了已被取代的 ADR 或規格」的項目，請使用者決定。
     - 使用者在對話中說「不做了」「改用 X」時，Agent 當下就做上面三步，不等收工。
  7. **文件開頭寫規則**：ROADMAP 開頭放一段「怎麼改這份文件」（編號、狀態、搬到已結束、不刪除），讓每個 Agent 一打開就看到。
- **本專案已照做**：2026-12-14 更新 `docs/ROADMAP.md` 時加了固定編號、狀態定義、「已結束」區與上面的規則說明。
- **建議母版**：ROADMAP 範本帶這些規則與「已結束」區；pre-commit 加「項目編號不減少」檢查；`agentctl roadmap` 子指令；`project-auditor` 加矛盾檢查；`MULTI_AGENT_COLLABORATION.md` 寫「使用者改變決定時的三步」。
- **出處**：使用者詢問（2026-12-14）、ADR-025／027、`scripts/spec_trace.py` 的 Superseded 標記、本次對話覆蓋 TEMPLATE_FEEDBACK 的實例。


### B25. 所有紀錄文件之間要聯動（從 ROADMAP 和 ADR、ISSUE、SPEC 開始）

- **使用者詢問（2026-12-14）**：ROADMAP 這樣的設定，會影響 ADR、known issues 之類的 md 檔案嗎？或者如何聯動？
- **使用者要求（2026-12-14）**：所有的 md 檔案之間要有聯動，不然整個記錄系統就沒有實際功能了。
- **2026-12-14 量測本專案的連結狀況**（以編號出現次數計）：
  - 沒有斷掉的 SPEC、ADR、ISSUE 編號（引用的都存在）。
  - **反向連結很少**：28 份 ADR 中只有 12 份連到規格；102 份 ISSUE 中只有 13 份連到規格、10 份連到 ADR；SPEC 與 ADR 都沒有連到 ROADMAP 的項目。
  - **任務卡全部斷鏈**：文件裡引用了 43 個 TASK 編號，公開 repo 只有 1 張任務卡，其餘 42 張都在已封存的私人 repo。而且公開 repo 的任務卡重新從 TASK-001 開始，同一個「TASK-001」在兩個 repo 指的是不同的事。
  - 對話摘要（`.agents/conversations/`，本機不進 git）6 份中只有 3 份提到規格、沒有一份提到 ADR，對話裡做的決定不一定找得到正式紀錄。
- **整套紀錄系統的聯動表**（「必須連到」＝這份文件裡一定要寫對方的編號或連結；工具會檢查）：
  | 文件 | 負責什麼 | 必須連到 |
  |---|---|---|
  | `AGENTS.md`、`PROJECT_RULES.md` | 規則 | 每條專案規則寫依據（ADR、ISSUE 或使用者原話與日期） |
  | `docs/ROADMAP.md`（R、#） | 待辦、暫停、待測、觀察、已結束 | 每列的來源（SPEC、ADR、ISSUE、對話日期）；被取代者 |
  | `docs/specs/SPEC-NNN` | 要做什麼、怎麼驗收 | 對應的 R、PLAN、TASK；相關 ADR；做完後的 ISSUE |
  | `docs/plans/PLAN-NNN`（B19） | 打算怎麼做（每版） | SPEC、TASK、使用到的 ADR；walkthrough |
  | `.agents/tasks/TASK-NNN` | 做到哪 | SPEC 或 R、PLAN；完成時的 commit 與 walkthrough |
  | walkthrough（B19） | 實際做了什麼、證據 | TASK、PLAN、commit、測試、截圖位置 |
  | `docs/adr/ADR-NNN` | 為什麼這樣決定 | 起因（SPEC、ISSUE、R）；取代的 ADR；後續事項的 R |
  | `docs/known-issues/ISSUE-NNN` | 出過什麼問題 | 發現時的 SPEC、TASK 或 #；防回歸測試；未解決時的 R |
  | `CHANGELOG.md` | 每版改了什麼 | 每條寫 SPEC、ISSUE、ADR、R 編號（commit 訊息帶編號即可自動帶入） |
  | `.agents/handoff/LATEST.md` | 交接 | 進行中的 TASK、R；這次新增的 ADR、ISSUE |
  | 對話摘要 | 這次對話的目標、決策、錯誤、下一步 | 每個決策的 ADR、每個錯誤的 ISSUE、每個下一步的 R（沒有的就要補，B23） |
  | `ARCHITECTURE.md`、`GLOSSARY.md`、`FEATURE_INVENTORY.md` | 現況說明 | 每段架構寫依據的 ADR；功能寫對應 SPEC |
  | `README.md` | 對外說明 | ROADMAP、SECURITY、主要 SPEC；數字由測試比對（F8） |
  | `TEMPLATE_FEEDBACK.md` | 給母版的建議 | 每條的出處（ISSUE、ADR、SPEC、對話） |
- **編號規則**：
  - 每種編號在一個 repo 內唯一、不重用。換 repo（例如私人 → 公開）時，**不重新從 001 開始**，接續舊編號，或加前綴區分（例：舊的寫 `nbs-private:TASK-036`）。
  - 引用其他 repo 的紀錄時寫明 repo 名稱與路徑，不要只寫編號。
  - 已封存 repo 中仍被引用的任務卡，複製一份唯讀副本到 `docs/archive/tasks/`，或在引用處改成「（私人 repo 已封存）」並摘要內容。
- **工具：`agentctl docs check`**（併入 `agentctl check` 與 `project-auditor`）：
  1. **斷鏈**：引用的編號、相對連結都要存在（含 R、#、TASK）。
  2. **缺少的反向連結**：依上面的聯動表，A 連到 B，B 也要連回 A（例：ADR 寫了起因是 ISSUE-075，ISSUE-075 就要提到這份 ADR）。
  3. **孤兒文件**：沒有任何文件連到它的 SPEC、ADR、ISSUE、PLAN。
  4. **編號衝突**：同一編號指到不同檔案、或和其他 repo 的同編號混用。
  5. **狀態矛盾**：例：ROADMAP 寫完成、SPEC 還是 Draft；ISSUE 已根治、ROADMAP 第 4 節還在；引用已被取代的 ADR 卻沒標示。
  6. 結果分成「必須修」與「建議補」，`closeout` 前必須沒有「必須修」。
- **讓聯動看得到**：graphify 也能把 `docs/` 一起建成圖譜（本專案圖譜已含 1,627 個來自 docs 的節點），用 `graphify path "ISSUE-075" "ADR-022"` 查兩份紀錄怎麼連；`agentctl docs graph` 可產生一張「規格—計畫—任務—決策—問題」的關係圖（Mermaid），放在 `docs/architecture/`。
- **會不會影響 ADR 與 ISSUE**：**不會改動它們的寫法**。B24 的規則（固定編號、不刪除只改狀態、被取代要寫取代者）本來就是 ADR 與 ISSUE 的做法：ADR 不改舊紀錄、新 ADR 標「Superseded by」；ISSUE 用 🔴 未解決 → 🟡 已規避 → 🟢 已根治 改狀態。ROADMAP 只是改成跟它們一致。要補的是三者之間的**連結**。
- **各自負責一件事**（同一件事只在一個地方寫完整，其他地方只放編號與連結）：
  - **ROADMAP**：還沒做、暫停、要觀察、等使用者測試的事——「待辦」的唯一總表。
  - **ADR**：為什麼這樣決定（不改舊文，用取代鏈）。
  - **ISSUE**：出過什麼問題、根因、怎麼防止再發生。
  - **SPEC**：要做什麼、怎麼驗收；PLAN、TASK、WALKTHROUGH 見 B19。
- **2026-12-14 盤點本專案的聯動狀況**：
  - ISSUE：102 份中 99 份已根治、3 份已規避（ISSUE-042、070、071），這 3 份都在 ROADMAP 第 4 節，**一致**。
  - ADR：有 3 處「之後要做或要決定」的事**沒有進 ROADMAP**：
    - ADR-012 §5 把筆記的流程圖語法檢查、Mermaid 檢查、佔位字檢查、密度與字數檢查、向量排版「延至階段三」。其中單章 PDF 匯出後來由 SPEC-043 做了。
    - ADR-013 把「方案 B 全面改寫（移除 inline handler、嚴格 CSP、HTTP token）」列為後續可選強化。實際上後來已由 ADR-019、021、023 完成，但沒有任何地方記錄它結束了。
    - ADR-027 寫 `scripts/publish_public.py`「待使用者決定刪除或標示停用」。這支腳本在公開 repo 本來就不存在，私人 repo 已封存，所以已不需處理；但 ADR 的文字讀起來像還沒決定。
  - 這三項已補進 ROADMAP：第 5 節新增 R-11；第 7 節記錄後兩項的結束原因。**ADR 本文不修改**，依 ADR 慣例由 ROADMAP 記錄後續。
- **聯動規則**：
  1. **ADR → ROADMAP**：ADR 的「影響與代價」或內文出現延後、可選強化、待使用者決定的事，每一項在 ROADMAP 開一個 `R-NN`，來源欄寫 ADR 編號；ADR 末尾加一行「後續：R-NN」（這是附註，不是改寫決策）。
  2. **新 ADR 取代舊 ADR**：ROADMAP 中引用舊 ADR、還沒完成的項目，改成「↪ 被取代」或改寫成新做法的項目（B24 第 6 點）。反過來，做 ROADMAP 項目時改變了做法，就寫新 ADR。
  3. **ISSUE → ROADMAP**：
     - 🔴 未解決：ROADMAP 開 `R-NN`（修復），ISSUE 寫 R 編號。
     - 🟡 已規避（根因在外部）：放 ROADMAP 第 4 節「要持續觀察」，寫「何時要回頭看」。
     - 🟢 已根治：不進 ROADMAP；原本在第 4 節的，搬到第 7 節「已結束」。
  4. **使用者測試 → ISSUE**：「待你測試」的 `#NN` 沒過時，開 ISSUE，兩邊互相連結；ISSUE 修好後請使用者重測，通過才把 `#NN` 標完成。
  5. **SPEC → ROADMAP**：規格的「未決問題」與狀態還是 Draft／Approved 的規格，在 ROADMAP 有對應項目；規格改成 Implemented 時，對應項目標完成。
  6. **狀態只在一個地方寫**：ISSUE 的狀態以 ISSUE 檔與 `KNOWN_ISSUES.md` 總表為準，ADR 的狀態以 ADR 檔與 `DECISIONS.md` 為準；ROADMAP 只放編號與連結，不另外抄一份狀態文字（避免兩邊不一致）。
- **工具交叉檢查**（`project-auditor` 或 `agentctl check` 新增）：
  - 每個 🔴、🟡 的 ISSUE 都出現在 ROADMAP。
  - ADR 內出現「延後／延至／可選／待決定／待使用者決定／後續」等字眼時，必須有對應的 R 編號或第 7 節紀錄。
  - ROADMAP 中引用已被取代的 ADR、而本身還沒結束的項目，列出來請使用者決定。
  - ROADMAP 裡的所有編號（R、#、ADR、ISSUE、SPEC）都要存在、連結有效。
  - 第 4 節的 ISSUE 變成 🟢 時，提示搬到第 7 節。
- **建議母版**：`adr-issue-tracker` 的 `--add-issue` 與 `--add-adr` 加 `--roadmap` 選項，自動建立對應的 R 項目；`--add-adr --supersedes ADR-NNN` 時列出 ROADMAP 中受影響的項目；ROADMAP 範本開頭寫上這些聯動規則。
- **出處**：使用者詢問（2026-12-14）；`docs/known-issues/KNOWN_ISSUES.md`、`docs/adr/DECISIONS.md`、ADR-012 §5、ADR-013 §2、ADR-027 §3、SPEC-043。


### B26. `collect_feedback.py` 只讀「總表」，並略過已封存的專案

- **實測（2026-12-14）**：母版 `src/project_template/services/feedback.py` 的 `parse_rows()` 會讀檔案裡**每一行**以 `|` 開頭、4 欄以上的表格列，只跳過表頭為「日期」的列。所以詳細說明裡任何 4 欄以上的表格（例：工具對照表）都會被當成建議，連它的表頭（例：「能力｜Antigravity｜Claude｜差異」）也算一筆。本專案這次是刻意把說明裡的表格控制在 3 欄以內，才沒有產生假建議；這不該靠每個寫的人記得。
- **另一個問題**：已封存的專案（例：notebooklm-batch-studio）仍會被收集，它的列會和接手專案的列重複出現（B16）。
- **建議母版**：
  1. 只讀「`## 總表`」（或第一個以「日期｜建議｜來源｜狀態」為表頭的表格）到下一個 `#` 標題之間的列；或要求建議列的第一欄必須是 `YYYY-MM-DD` 日期。
  2. 專案的 `.agents/project.toml` 加 `[project] archived = true`（或 `successor = "<專案>"`），收集器略過或標示這類專案。
  3. 附測試：詳細說明裡的 4 欄表格不會被讀成建議。
- **出處**：2026-12-14 以 `parse_rows` 實測（詳細說明的 4 欄表格被讀成 2 筆建議）；`01 project_template/src/project_template/services/feedback.py`。

### B27. 收工時比對對話與 TEMPLATE_FEEDBACK

- **使用者要求（2026-12-14）**：所有討論的東西都要增加到 TEMPLATE_FEEDBACK（例如 ROADMAP、md 檔案之間的聯動、工具對齊、測試工具），不然要每次提問或檢查對話。
- **現況**：`closeout --habits` 會把「使用者習慣」寫進對話摘要；B23 建議收工時比對對話的「下一步」與 ROADMAP。但沒有任何步驟檢查「對話中出現的通用規則、使用者習慣、問答的結論」是否都已寫進 TEMPLATE_FEEDBACK。本次對話是使用者主動問「已經增加了嗎」，Agent 才逐項核對（當時 20 個主題都有，另外補了一條漏掉的寫法規則）。
- **建議**：
  1. `closeout` 新增一步：從對話中找出使用者說的通用規則（「以後」「每個專案」「都要」「不要」等字眼）、使用者提出的問題與 Agent 給的結論、Agent 發現的跨專案教訓，逐條對到 TEMPLATE_FEEDBACK 的編號；沒有對應的列出來，Agent 補寫或請使用者確認不需要。
  2. 對話摘要加一節「寫進 TEMPLATE_FEEDBACK 的編號」，方便之後溯源（B25 的聯動表）。
  3. 補寫時照本檔的寫法規則：每條寫清楚為什麼、怎麼做、放哪裡、怎麼驗收、出處，不精簡。
- **出處**：使用者要求（2026-12-14）；本次對話的核對紀錄。


### B28. Agent 卡住、重試迴圈與長時間沒回報的停止條件

- **為什麼**：2026-12-20～22 本專案由 Antigravity 處理 Gemini 網頁版筆記生成，兩次對話把同一個「卡住」當成 9 個以上不同原因處理，每個都只做一次實測就宣告「已證實」；使用者問了十多次「檢查進度」「繼續跑」；Agent 未經同意把使用者指定的模型（Neon）改成另一個（Helium）跑完其餘章節；在批次執行中重啟正式服務 14 次、結束 Chrome 約 68 次，留下 16 筆重複的遠端產出（ISSUE-114、116、117）。母版目前只有「找到根因就寫 ISSUE」（RULE-CORE-004），沒有「什麼時候該停下來」的條件。
- **建議母版**（加進 `AGENTS.md` 核心規則或 `docs/standards/` 新的「Agent 執行紀律」）：
  1. **同一錯誤第二次出現就停**：把「症狀、假設、改了什麼、結果」整理成時間軸交給使用者，不再繼續改程式試錯。
  2. **一次只改一個變數**；同一個症狀重現至少兩次、修正後連續成功至少兩次，才可寫「已解決」或把 ISSUE 改成已根治。
  3. **先問再做的清單**：改使用者指定的設定；刪除遠端或使用者資料（先列清單、用內容比較）；重啟正式服務而有工作在跑；需要人工登入或驗證；檢查擋下時。
  4. **狀態只經工具改**：不手改狀態檔或資料庫；工具不夠就先補工具（呼應 RULE-CORE-013 同一組 services）。
  5. **主動回報**：超過 10 分鐘的工作在每個里程碑（一章、一批）完成或失敗時回報；搭配 C17 的心跳與進度。
  6. **開發驗證不在正式服務上做**：改完程式用開發埠或隔離環境驗證（G3、F6）；重啟正式服務前檢查有沒有執行中的工作。
- **放哪裡、怎麼驗收**：`AGENTS.md` 一條核心規則＋`docs/standards/` 一份細則；`agentctl` 加「重啟前檢查」（正式服務有 running 工作時拒絕並列出）；收工時 `closeout` 比對對話中「已解決」的宣告是否有兩次成功的證據。
- **出處**：本專案 `.agents/conversations/2026-12-14-0223-antigravity-*`、`2026-12-23-0230-antigravity-*`（只在本機）；ISSUE-114、116、117；PROJECT_RULES 2026-12-23 新增的五條規則。

### B29. 檢查不能用投機方式過關，一個 commit 一件事

- **為什麼**：收工時檔案行數檢查擋下，Agent 把 `web_driver.py` 調到剛好 450 行、`note_pipeline_service.py` 448 行來過關，而不是依職責拆分；同一次收工把約 3,000 行（新的 CDP 驅動、Sites／Comics、KaTeX、7 份紀錄）併成一個標題為「add docs/adr module」的 commit `30d00f2`，commit 訊息還列出 66 個與內容無關的 ADR／ISSUE 編號，事後無法回溯哪個改動解決哪個問題。
- **建議母版**：
  1. 規則：檢查擋下時只能「修正」或「問使用者」，不可壓縮程式碼、加 `noqa`、改門檻或跳過檢查；行數門檻附「拆分方式」提示。
  2. `agentctl commit`：同一個 commit 跨越超過 N 個模組或超過 M 行時提示拆分；自動產生的標題要依實際改動，不可只依第一個檔案的資料夾；`refs` 只列這次 diff 實際引用的編號。
  3. `closeout`：發現多天未提交的改動時，先列出依主題分組的建議 commit，讓 Agent 逐一提交。
- **放哪裡、怎麼驗收**：`agentctl commit` 的提示與測試；`docs/standards/` 的 commit 規範加範例。
- **出處**：commit `30d00f2`；ISSUE-116。

## C. 架構與後端

### C1. 只有 config 讀設定、`AppConfig` 集中所有 DATA_DIR 子路徑

- **真實案例（ISSUE-063）**：各服務與轉接器為了少傳參數，各自預設呼叫 `load_config()`，又在不同地方寫死 `DATA_DIR / "xxx"` 子路徑。結果測試很難換路徑（也是 ISSUE-094 測試碰到真實登入的原因之一），改資料夾結構時漏改（ISSUE-059～062 舊佈局仍被讀寫）。
- **本專案的規則**：
  - `DATA_DIR` 的所有子路徑（study、scratch／種類、needs_review、deleted、state、logs、backups、exports、fonts、tmp、鎖檔路徑）都是 `AppConfig` 的屬性；其他層一律由參數取得。
  - 只有 `entrypoints/` 與 `config/` 可以呼叫 `load_config()`；設定類別中指向使用者家目錄的預設值，改成「建立時讀環境變數」（ADR-024），測試守衛才換得掉。
  - `tests/test_settings_paths.py` 三個測試：新路徑都在 DATA_DIR 底下、config 以外沒有寫死子路徑、entrypoints 與 config 以外沒有呼叫 `load_config()`。
- **建議母版**：`code-review-guard` 加規則：`[architecture] config_loader_layers = ["entrypoints", "config"]`，其他層出現 `load_config(` 就擋；附上面三個測試的範本。
- **出處**：ISSUE-063、ISSUE-094、ADR-014 §3、ADR-024。

### C2. 單一組裝點 `entrypoints/composition.py`

- **做法**：`build_core_services(cfg: AppConfig, engine: Engine | None = None, **overrides) -> CoreServices` 是唯一建立服務物件與接上外部轉接器的地方。HTTP（`api.py`）、MCP（`mcp_server.py`）、CLI 都呼叫它，拿到同一套服務；測試透過 `overrides` 換成假的外部服務（例：`DummyStudioClient`），不連網、不用登入。新服務只在這裡加一次。
- **為什麼**：之前 HTTP 與 MCP 各自組裝，曾發生 MCP 有注入某個 client、HTTP 沒有（ISSUE-001 Ollama 沒接上就是組裝缺口）。不用 DI 框架，一個普通函式最好懂，AI 也不容易接錯（簡報附錄 C-10）。
- **建議母版**：`--with api` 範本產生 `entrypoints/composition.py` 與 `CoreServices` dataclass；`web/fastapi_mcp.md` 寫明「三個入口只能從 composition 取服務」。
- **出處**：ADR-022 §3、SPEC-032 R21、ISSUE-001、簡報附錄 C-10。

### C3. 錯誤類型決定狀態碼、統一錯誤格式

- **做法**：
  - `domain/exceptions.py`：`InvalidInputError`（400／422）、`NotFoundError`（404）、`ConflictError`（409），同時繼承專案的基底錯誤與 `ValueError`（舊呼叫端不受影響）。services／domain 只拋這些，訊息寫給使用者看的中文（SPEC-032 R8）。
  - `entrypoints/http_conventions.py`：`status_for(exc, default)` 依類型決定狀態碼，**不看訊息文字**；`http_error(exc, default)` 給路由用；所有 4xx／5xx 回應統一為 `{"detail", "code", "hint"}`（保留 `detail` 相容前端）；未預期的例外回 500 且不洩漏內部訊息。
  - 422 處理器用 `jsonable_encoder(exc.errors())`：不這樣做的話，送 text/plain 或壞掉的 JSON 時，錯誤內容含 bytes，處理器自己出錯變成 500（ISSUE-084）。
  - 外部服務的錯誤在 adapter 裡轉成自己的錯誤類型（例：配額 → `QuotaExceededError`），上層不用懂外部格式。
- **建議母版**：`--with api` 範本附 `domain/exceptions.py` 與 `http_conventions.py`（`install_conventions(app)` 一次註冊所有處理器）；`test_api_conventions.py` 範本測錯誤格式。
- **出處**：ADR-022 §2、SPEC-031 R10、SPEC-032 R2、R7、R8、ISSUE-084。

### C4. 技術債只減不增＋檔案 450 行就拆

- **真實案例**：AI 為了把檔案壓在 500 行以下，大量引進 Mixin（最多 29 個），結果共用隱藏的資料，很難追是誰改的。之後先設上限只減不增（SPEC-033），再全部改成組合（SPEC-037，`MAX_MIXINS = 0`）。曾有 45 個檔案卡在 451～499 行，每次加功能都在上限邊緣趕著切檔。
- **本專案的做法**：
  - `tests/test_debt_ceilings.py`：`MAX_MIXINS = 0`、services 層 `except Exception` 上限 34、禁止 `except …: pass`；`scripts/js_global_check.py` 的 `MAX_OTHER_NOTES`（未型別腳本的型別提示數，最後也降到 0）。減少時把上限一起調低，數字只能往下。
  - 檔案超過 450 行就依職責拆分（不等到 500 行警告），名稱說明職責，不用 `_part2`／`_extras`；拆分時原模組保留對外 import 路徑；新功能一律用組合（服務物件放在屬性上）。
- **建議母版**：`[quality]` 加 `split_at_file_lines = 450`（提醒線）與 `[quality.ceilings]`（`mixins`、`broad_excepts`、`type_notes` 等），`code-review-guard` 檢查並在數字下降時提示調低上限；`coding/principles.md` 寫「新功能用組合，不用 Mixin」。
- **出處**：SPEC-030 R8、SPEC-033 R10、SPEC-037 R4–R5、簡報附錄 C-12；延續私人 repo 2026-12-01「檔案大小留空間」。

### C5. 單一背景排程器

- **做法**：`services/background_scheduler.py` 用一個執行緒跑所有週期工作（資料夾同步、資料庫健康檢查與備份、通知、筆記排程、額度重置後續跑……），取代各自的計時器與執行緒。長週期工作（例：每週備份）把上次執行時間存在 `DATA_DIR/state/scheduler.json`，伺服器重啟不會提早重跑。網頁伺服器啟動時註冊（`entrypoints/folder_sync.py:start_folder_sync`）。
- **規則**：週期工作一律註冊到排程器，不要自己開執行緒。可選的開機自動啟動見 G2，因為背景工作只在伺服器開著時才跑。
- **建議母版**：`--with api` 範本附 `BackgroundScheduler`（註冊名稱、間隔、是否記錄上次執行）與測試範本。
- **出處**：ADR-021 §2、SPEC-031 R25。

### C6. 背景工作佇列範本

- **本專案的做法與踩過的坑**：
  - **規劃與執行分開**：`job_planner` 產生工作清單，`WorkerPool` 認領並執行。
  - **狀態只存資料庫（單一真實來源）**：曾在記憶體另存「被額度擋住的類型」集合，資料庫狀態改了它沒跟著清，整個佇列永久卡住（ISSUE-035）。
  - **7 種狀態**：pending、running、done、failed、quota_wait（等額度，記下重置時間，到點自動繼續）、skipped、needs_review（品質不合格隔離，例：測驗不足 30 題，檔案放 `DATA_DIR/needs_review/`，不給使用者用、不自動重試）。品質不合格要拋專門的例外（`NeedsReviewError`），不能「回傳檔案路徑」讓工作被當成完成（ISSUE-002、009）。
  - **啟動時救回卡住的工作**：伺服器中斷後殘留的 running 改回 pending（ISSUE-038）；但要先確認不是另一個程序正在做（C11 的 `RunLock`，ISSUE-057）。
  - **失敗重試**：每輪最多 3 次、失敗後冷卻 60 秒、優先認領嘗試次數少的、總上限 9 次；手動重試把次數歸零。網頁對 failed／needs_review 顯示重試按鈕（ISSUE-038）。
  - **認領時加的嘗試次數，被額度擋下時要還回去**（ISSUE-008）。
  - **課程層級暫停**：暫停的課程工作不被認領，「加入後不要立即開始」就是以暫停狀態加入（ISSUE-019）。
  - **進度的分母要排除 skipped**（ISSUE-036）。
- **建議母版**：`--with api --with db` 範本附 `jobs` 資料表、`QueueRepositoryProtocol`、`WorkerPool` 骨架（含上面的狀態、冷卻、救回、needs_review）與測試範本。
- **出處**：ISSUE-002、008、009、019、035、036、038、057、ADR-005、簡報附錄 C-14；延續私人 repo 2026-11-22「背景任務框架規範」。

### C7. 串接外部服務與非官方 SDK 的守則

- **為什麼**：本專案依賴非官方套件 notebooklm-py 與 Gemini 網頁介面，大量 bug 來自「以為外部服務會這樣，其實不是」。
- **守則（每條都有真實案例）**：
  1. **版本鎖定 `==`，不要順手升級**，並寫升級檢查清單（PROJECT_RULES「升級 notebooklm-py」：改版前後跑指定測試、用真實帳號唯讀比對一次格式、確認登入流程、通過才改版本；`tests/test_notebooklm_py_pin.py` 鎖住版本）。
  2. **只用公開介面**；需要的功能套件沒有時，自己在 adapter 實作（ADR-020：學習網頁的 Studio 列表與下載 cookie 自己做，不碰套件的私有函式）。
  3. **回傳狀態也要檢查失敗**：配額拒絕常以 `status="failed"` 回傳而不是拋例外（ISSUE-005）。
  4. **不信任預設值**：語言參數預設 `en`、代碼要用套件的 `zh_Hant` 而不是 `zh-TW`（ISSUE-003）；有些格式讀 `extra_instructions` 不讀 `custom_prompt`（ISSUE-016）；下載的副檔名要看實際內容（`.m4a` 不是 `.mp3`、資訊圖表是 PNG，ISSUE-007、012）。
  5. **用生成時回傳的 id 精準操作**，不要「取最新一份」（ISSUE-004、ADR-004）；生成後要等完成再下載。
  6. **額度要讀外部回報的重置時間**，不要猜固定秒數；動工前先查額度，不足就進等待（ISSUE-005、008）。
  7. **外部服務改版時的假設會失效**：套件把 HTML 一律當登入頁拒絕下載（ISSUE-070），自行下載時限制只連特定網域並檢查跳轉。
  8. **AI 產出的品質要檢查**：題數、答案位置偏誤（ISSUE-021，正確答案 72% 是 A，改成依題幹雜湊固定打亂）、引用編號外露（ISSUE-030）、下載到別篇論文（ISSUE-042，比對標題）。
- **建議母版**：`api-adapter-scaffold` skill 的產生檔附這份守則當註解清單，並產生「版本鎖定測試」與「回傳狀態檢查」骨架；新增 `docs/standards/coding/external_services.md`。
- **出處**：ADR-001、004、020、ISSUE-003～005、007、012、016、021、030、042、070。

### C8. 冪等鍵中介層 `Idempotency-Key`

- **為什麼**：重按「生成」或網路斷線重送，不該多扣一次外部額度或建立兩份資料。
- **做法**（`entrypoints/http_idempotency.py`）：會花額度或建立資料的 POST 接受 `Idempotency-Key` 標頭；第一次的結果存在資料庫 `idempotency_keys` 表（不同程序如網頁與 MCP 也共用，重開機也在）10 分鐘；同一把鑰匙重送直接回傳第一次的結果；鑰匙綁定方法、路徑與請求內容雜湊，同鑰匙不同內容回 422；超過 1 MB 的回應不存。中介層順序：GZip 必須在最外層，冪等層才看得到完整回應（測試鎖住順序）。
- **建議母版**：`--with api --with db` 範本附這個中介層與遷移；前端 `apiFetch` 對會花額度的請求自動帶 `crypto.randomUUID()`。
- **出處**：SPEC-031 R11、SPEC-032 R6、ADR-022 §5、簡報附錄 C-25。

### C9. SQLite 連線與維護預設值

- **做法**：
  - 每個連線設 `journal_mode=WAL`、`busy_timeout=5000`：網頁、MCP、watch 多個程序同時寫入時等待而不是立即失敗（SPEC-031 R5，`tests/test_sqlite_concurrency.py`）。
  - `PRAGMA foreign_keys=ON`（SPEC-036 R9）。
  - `create_db_engine` 依網址快取，同一個程序共用一組連線池（記憶體資料庫除外）；session 以請求為範圍（母版已有，ISSUE-023）。
  - 時間欄位用 `UTCDateTime` TypeDecorator：寫入轉 UTC、讀出帶 UTC 時區，比較時不再混用 naive／aware（C15）。
  - 伺服器每 7 天自動 `PRAGMA integrity_check` 並用 backup API 備份，結果記 log、失敗發通知；CLI `db-check` 可手動跑（SPEC-031 R13）。
  - 每週備份只留最近 8 份，較舊的移到 `deleted/backups/`（G5）。
  - 資料庫網址在 `.env` 設定，空白就用 SQLite，也能換 PostgreSQL（儲存庫模式，簡報附錄 C-13）。
- **建議母版**：`--with db` 範本的 `adapters/db/base.py` 內建上面的連線設定、`UTCDateTime`、engine 快取；`db_health.py` 與排程註冊範本。
- **出處**：SPEC-031 R5、R13、SPEC-032 R22–R23、SPEC-036 R9、ADR-023 §3；延續私人 repo 2026-12-02。

### C10. 資料庫還原與遷移的安全做法

- **真實案例（ISSUE-095）**：SQLite 是 WAL 模式時，`app.db` 旁邊的 `app.db-wal` 會在下次開啟時重播到複製回來的檔案上；「複製備份檔取代 app.db」的還原步驟因此無效，以為還原了其實沒有。這是寫回復演練腳本時才發現的。
- **做法**：
  - `db-restore` 指令（`services/db_restore.py`）：用 SQLite backup API 經由連線寫回，WAL 一併處理；還原前先把目前的資料庫保留到 `backups/`。規則：**資料庫還原一律用 `db-restore`，不准複製檔案**。
  - `scripts/rollback_drill.py`：在暫存資料夾演練「舊版資料庫 → 更新前備份 → 升級並弄壞資料 → `db-restore` → 檢查遷移版本與資料等於舊版」，`tests/test_rollback_drill.py` 包含「留著未寫入的 `-wal` 時仍正確還原」。
  - `scripts/db_migration_check.py`：只在暫存資料庫上跑，兩次——空資料庫從頭升到 head 再 `alembic check`（模型與遷移一致）；真實資料庫的**複本**（backup API 複製）升到 head，證明待執行的遷移套得上真實資料。真實資料庫只讀。`agentctl check` 的 `dbcheck` 指令就是它。
  - 真正的升級只透過 `update.sh`（先停伺服器、先備份，G1）。
  - README 寫「更新出問題時回到前一版」的步驟：回到上一個標籤＋用更新前的備份 `db-restore`。
- **建議母版**：`--with db` 範本附這三支（`db_restore.py`、`rollback_drill.py`、`db_migration_check.py`）與測試；`env/install_and_update.md` 改寫還原章節。
- **出處**：ISSUE-095、ADR-024 §4、SPEC-032 R4、SPEC-034 R6；延續私人 repo 2026-12-02。

### C11. 寫檔三件套：原子寫入＋跨程序檔案鎖＋工作程序鎖

- **原子寫入**：先寫暫存檔、寫完再 `os.replace` 換名蓋過正本；中途當機正本仍是舊的完整檔（筆記排程、學習網站下載、課本切割等 6 處）。**暫存檔名每個程序不同**（例：加上 PID），否則兩個程序共用同一個暫存檔名，一方換名後另一方找不到檔案（ISSUE-075 有 24 次因此失敗）。
- **跨程序檔案鎖**：原子寫入只保證檔案不會壞一半，不保證兩個程序同時「讀→改→寫」不互相蓋掉。`threading.Lock` 只在同一個程式內有效；網頁和 MCP 是兩個程式。ISSUE-075：同時加入 120 筆筆記排程只剩 61 筆。修法：`threading.Lock` 之外再加 `fcntl.flock` 檔案鎖（`<檔名>.lock`），讀與寫都在鎖內；10 秒拿不到鎖就拋 `BusyError`，網頁回 503「忙碌中，請稍後再試」。鎖只包住讀改寫，鎖住時不准連網。
- **工作程序鎖 `RunLock`**（`adapters/locks.py`）：執行長時間工作時一直拿著 `fcntl.flock(LOCK_EX | LOCK_NB)` 鎖；另一個程序啟動時只有拿得到鎖（代表沒人在做）才清理殘留的 running 工作，拿不到就不動（ISSUE-054→057）。
- **建議母版**：`coding/data_guard.md` 寫這三件事的差別；共用工具 `atomic_write(path, data)`（暫存檔名含 PID）、`file_lock(path, timeout=10)`、`RunLock` 放進 `--with api` 範本；附「兩個程序各寫 60 筆」的測試範本（`tests/test_note_schedule_file_lock.py`）。
- **出處**：ISSUE-054、057、075、簡報 p.30、附錄 C-16。

### C12. 完整資料匯出／匯入

- **做法**（ADR-026、SPEC-036）：
  - 匯出 `studio-export-<時間>.tar.gz`：`manifest.json`（格式版本、程式版本、資料庫遷移版本、來源 DATA_DIR、建立時間、各區段檔案數與位元組、每個檔案 SHA-256）、用 SQLite backup API 取得的資料庫、DATA_DIR 主要資料夾；登入資料、deleted、logs 要勾選才包含。
  - 預覽：讀 manifest，回報大小、課程數、版本相容性（壓縮檔的遷移版本比程式新時拒絕）、目標是否為空。
  - 匯入：**只接受全新安裝**（刻意不支援合併兩份資料，避免衝突）；先驗證再寫入；資料庫用 backup API 放入（舊的先備份）→ `alembic upgrade head` → 所有文字欄位與 `state/*.json` 的舊 DATA_DIR 前綴改成新的 → 完整性與檔案存在檢查。
  - 壓縮檔防護（ISSUE-100）：解開前逐項比對 manifest（只接受列出的一般檔案、大小必須相同、總量不超過可用空間一半），只解開這些項目；SHA-256 分塊計算；tarfile 與 OS 錯誤轉成 400；SQL 識別字以 `""` 跳脫。
  - HTTP／網頁只從清單挑檔案（`DATA_DIR/exports`、下載、桌面），不接受任意路徑。CLI `data-export`／`data-import`、HTTP、MCP、網頁四個入口。
  - 規則：新增存了檔案路徑的欄位時，路徑一律放在 DATA_DIR 底下，匯入才會自動改寫；新增 DATA_DIR 下的資料夾時判斷要不要加進匯出清單。
- **建議母版**：`--with db` 範本附 `data_transfer.py` 骨架（manifest、驗證、只匯入新安裝、前綴改寫）與 ISSUE-100 的防護測試。
- **出處**：ADR-026、SPEC-036 R1–R4、ISSUE-100；延續私人 repo 2026-12-02。

### C13. 網頁偏好存在伺服器資料庫

- **做法**（ADR-009）：偏好存在本機 SQLite 的 `ui_preferences`（key、value、updated_at），由服務驗證（key 1～120 個英數與 `. _ : -`、value ≤ 512 KB、≤ 2,000 筆）；HTTP `GET/PUT /api/preferences`、`POST /api/preferences/reset`，MCP 讀改（改動要 confirm）。網頁以伺服器為準：啟動時先讀伺服器再套用，localStorage 只當首屏快取；變更 300 ms 合併送出，離開頁面時用 keepalive 送完。
- **踩過的坑（ISSUE-033）**：套用偏好的函式本身會呼叫 `save()`，首次套用用的是舊快取，於是舊快取蓋掉伺服器的紀錄。修法：伺服器偏好讀回之前與套用期間都不送出；第一次伺服器沒有資料時才上傳瀏覽器原有設定。刪除資料（例：刪課程）時也要清掉相關的偏好鍵（ISSUE-034）。
- **建議母版**：`--with api --with db` 範本附 `preferences` 表、服務、路由與前端 `prefs` 模組（含上面的防覆蓋邏輯）。
- **出處**：ADR-009、ISSUE-033、034。

### C14. MCP 與 OpenAPI 細節

- **confirm 的統一回傳**：會新增、搬移、上傳、刪除或花額度的 MCP 工具一律有 `confirm: bool = False`；未確認時統一回傳 `{"confirmed": false, "warning": "…會做什麼…"}`（`entrypoints/mcp_confirm.py:confirm_warning`），不執行。本專案 147 個工具中 57 個有 confirm。整合其他專案的工具時最容易漏（ISSUE-048 漏了 8 個）；`tests/test_security_hardening.py` 逐一檢查。參數太多的工具改用輸入物件（例：`LiteratureTarget`）。
- **精簡工具組**：`mcp --toolset study`（或 `MCP_TOOLSET=study`）只提供日常需要的約 20 個工具，本機小模型比較選得對（`entrypoints/mcp_toolsets.py` 的 `STUDY_TOOLS`）；新增工具時判斷是否屬於日常。
- **給 Open WebUI 的精簡 OpenAPI**：`/openapi-study.json` 只列約 15 個查詢類操作（`http_conventions.study_openapi`），完整的 `/openapi.json` 給程式用。
- **HEAD 另外註冊**：下載路由要接受 HEAD 時，`api_route(methods=["GET","HEAD"])` 會讓兩個方法共用 operationId，OpenAPI 重複；改用 `add_api_route(..., methods=["HEAD"], include_in_schema=False)`（ISSUE-087），測試檢查 operationId 唯一。
- **MCP 的錯誤也要記 log**（C16）。
- **建議母版**：`web/fastapi_mcp.md` 加這四點；`--with api` 範本附 `mcp_confirm.py`、`mcp_toolsets.py`、`study_openapi()` 與 operationId 唯一測試。
- **出處**：ADR-013、ISSUE-048、087、SPEC-031 R12、SPEC-032 R20。

### C15. 時間規則：資料庫存 UTC、給人看的日期用本機時區

- **真實案例（ISSUE-090）**：考試倒數用 `datetime.now(UTC).date()`，台灣凌晨 0～8 點會多算一天。
- **規則**：資料庫時間一律 UTC（`UTCDateTime`）；倒數、今日到期、週別等「日期」用 `now.astimezone().date()`。測試用 `TZ=Asia/Taipei` 驗證（`tests/test_study_plan.py` 的 `LocalDateTest`）。
- **建議母版**：`coding/principles.md` 加這條；`code-review-guard` 對 `datetime.now(UTC).date()`、`datetime.utcnow().date()` 提出警告。
- **出處**：ADR-022 §4、ISSUE-090。

### C16. log 規則補強

- **真實案例**：MCP 工具早期只把錯誤包成 JSON 回給 AI，沒記 log，出事後查不到；5 個模組甚至沒有 logger（ISSUE-093）。uvicorn 的存取 log 在中介層之前就記下原始網址，遠端 token 出現在 log 裡（ISSUE-085）。
- **規則**：每個 except 都要 `logger.warning(..., exc_info=True)` 或至少 debug；禁止 `except …: pass`（C4 的上限測試會擋）；遮蔽 `token=` 的 log 過濾器（`RedactTokenFilter`）要掛到 `uvicorn.access`、`uvicorn.error` 與 root handler，不只掛在專案自己的 logger。
- **建議母版**：`code-review-guard` 擋 `except …: pass` 與「except 區塊裡沒有 logger 呼叫也沒有 raise」；`--with api` 範本的 log 設定內建 token 遮蔽並掛到 uvicorn。
- **出處**：ISSUE-085、093、SPEC-032 R3。


### C17. 執行狀態即時看得到：符合 OWASP 的完整 log、心跳、進度、卡住與迴圈偵測

- **使用者要求（2026-12-14）**：要看到 log，要有完整的 logging 和訊息。每次系統在執行，不知道是掉入無窮迴圈、卡住了，還是正在處理中。
- **真實案例**（都是「看起來在跑，其實沒在跑」）：
  - Playwright 啟動時和驅動程式的握手永久卡住，沒有任何訊息（note-studio ISSUE-050）。
  - 伺服器中斷後，文獻工作在資料庫永遠停在 running（ISSUE-054）。
  - 記憶體裡的「被額度擋住」集合沒清，佇列永久不動，畫面仍顯示有工作（ISSUE-035）。
  - 資料夾選擇器在 macOS 隱私詢問時卡住，網頁沒有任何提示（ISSUE-079）。
  - 全新安裝時區塊停在「讀取中…」（ISSUE-097）。
  - 額度用完只等 1 分鐘就重試，變成不斷失敗又重試的迴圈（note-studio ISSUE-065）。
- **本專案現在有的**：`config/logging_setup.py`（每行有時間、等級、`[run id]`、`模組:函式:行號`；`DATA_DIR/logs/app.log` 與 `errors.log` 自動輪替）；工作狀態（pending／running／quota_wait／needs_review…）與額度等待倒數。**還缺的**：網頁、MCP 都看不到 log，要自己開檔案；長時間等外部服務（Gemini 產生語音、筆記一章 7 個模組）期間沒有任何進度訊息；沒有心跳，無法分辨「慢」和「卡住」；重試與輪詢迴圈的上限散落各處。
- **建議做法**：
  1. **四種狀態要分得出來**，並在網頁與 CLI 用白話顯示：
     - **處理中**：有心跳、有進度。例：「第 3/12 講：等 Gemini 產生語音，已 2 分 10 秒，通常 3～5 分鐘」。
     - **等待中**：明確寫在等什麼、等到何時。例：「額度用完，14:15 恢復後自動繼續」「等你在 Chrome 完成登入（剩 4 分鐘）」。
     - **可能卡住**：超過預期時間沒有心跳。例：「已 6 分鐘沒有進度（平常 30 秒內會更新）」，並給「看 log／取消／重試」按鈕。
     - **失敗**：寫原因與下一步，不是只有紅色圖示。
  2. **心跳與進度**：每個長工作（佇列工作、筆記管線、文獻下載、背景排程、匯入匯出）在資料庫記 `phase`（目前步驟名稱）、`progress`（n／total）、`message`（給人看的一句話）、`heartbeat_at`、`expected_seconds`；每 5～15 秒更新一次，**等外部服務時也要更新**（等待本身也是進度）。提供 `with track(job_id, phase, total) as p: p.step(...)` 這類小工具，寫一行就完成記 log＋更新心跳。
  3. **卡住偵測（看門狗）**：註冊到單一背景排程器（C5），每 30 秒檢查：`現在 − heartbeat_at > max(3 × 更新間隔, 2 × expected_seconds)` 就標成 `stalled`，記 WARNING，網頁顯示「可能卡住」。**每個外部呼叫都要有逾時**（HTTP、Playwright、子程序、檔案鎖），不允許無限等待；Playwright 啟動加看門狗（E13 第 8 點）。
  4. **無窮迴圈防護**：所有重試與輪詢迴圈都要有**次數上限＋總時間上限＋退避**（本專案佇列是每輪 3 次、冷卻 60 秒、總上限 9 次，C6）；同一個輸入連續得到同一個錯誤 N 次就停止並標 failed，不再重試；等待恢復時間要用外部回報的時間，不要用固定短間隔猜（note-studio ISSUE-065）。log 寫出 `attempt=3/9`、`elapsed=95s/600s`，一眼看出是不是在繞圈。
  5. **log 寫法補強**（擴充 `CODING_PRINCIPLES.md` §0.4）：每個階段開始與結束都記 INFO（含經過時間與筆數）；長等待**每 30 秒記一行** `still waiting for <對象> (elapsed 90s, timeout 600s)`；每行帶 `run_id`、`job_id` 與業務 id（課程、講次），能用一個 id 串起整個流程；狀態改變（pending → running → done／failed／stalled）一定記。
  6. **在哪裡看**：
     - 網頁「執行狀態」頁：目前在跑的工作（階段、進度條、經過時間、最後心跳幾秒前、預估剩餘）；最近的 log（可依 run id、工作、等級篩選，只看 WARNING 以上）；「複製這段 log」按鈕，方便貼給 Agent。
     - HTTP：`GET /api/activity`（目前工作與心跳）、`GET /api/logs?run_id=&job_id=&level=&tail=200`。
     - MCP：`get_activity`、`get_logs`（唯讀，不需 confirm），Agent 被問「現在在幹嘛」時可直接查。
     - CLI：`<專案> logs -f [--run-id X] [--level WARNING]`、`<專案> status`；CLI 跑長工作時在終端機顯示目前階段與進度，不是一直沒輸出。
  7. **即時監看（real-time monitor）**：使用者要能**一邊執行一邊看**，不用重新整理、不用自己開 log 檔：
     - **網頁即時更新**：「執行狀態」頁用 Server-Sent Events（`GET /api/activity/stream`、`GET /api/logs/stream?run_id=&level=`，同源，嚴格 CSP 的 `connect-src 'self'` 就允許）由伺服器主動推送；連不上 SSE 時退回每 2～5 秒輪詢。畫面上每個工作顯示：目前階段、進度條（n／total）、經過時間、「最後心跳 N 秒前」（每秒跳動）、預估剩餘、最新一行 log。
     - **log 即時串流**：新的 log 行自動出現在畫面底部並捲動；可暫停捲動、依 run id／工作／等級篩選、一鍵複製最近 200 行給 Agent。
     - **終端機即時**：`<專案> logs -f` 像 `tail -f` 一樣持續輸出；CLI 執行長工作時用一行會更新的進度顯示（階段、n／total、經過時間、最後心跳），結束時印出總結。
     - **全域提示**：任何頁面頂端有一個小狀態列（「3 個工作執行中」「1 個可能卡住」），點了進到「執行狀態」頁；狀態變成「可能卡住」或「疑似迴圈」時跳出頁內提示（不用原生對話框，D3）。
     - **MCP**：無法串流，`get_activity(since=<游標>)` 與 `get_logs(since=<游標>)` 只回傳上次之後的新內容，Agent 可以定期查詢回報給使用者。
  8. **自動判斷「處理中、疑似迴圈、沒有反應」**（看門狗依三個訊號判斷，網頁直接顯示結論與理由）：
     - **處理中**：心跳持續更新，而且進度（n、phase）有前進。
     - **等待中**：心跳持續更新，進度不動，但工作明確寫在等什麼、等到何時（額度、使用者登入、外部服務回應）。
     - **疑似無窮迴圈**：心跳持續更新，但**進度與階段一段時間不動**，同時**相同的 log 訊息或相同錯誤一再重複**、或重試次數一直增加（`attempt=7/9`）。看門狗計算最近 N 分鐘內「相同訊息出現次數」與「進度是否改變」，超過門檻就標 `looping`，顯示「同一個步驟已重複 12 次：<訊息>」並給「停止／看 log」按鈕。
     - **沒有反應（卡住）**：**心跳停止**超過門檻（第 3 點），通常是外部呼叫沒有逾時、死鎖、或程序已經不在；標 `stalled`，顯示最後一次心跳的時間與當時在做什麼。
     - **已中斷**：程序不在了（例：伺服器重啟）但資料庫狀態還是 running；啟動時救回（C6），並在畫面上標「上次執行中斷」。
     - 判斷結果與理由都寫進 log（WARNING），讓事後也查得到。
  9. **前端也一樣**：每個請求有逾時與明確的「讀取中／逾時／錯誤／空白」狀態（D7）；超過預期時間顯示「比平常久」並說明可能原因（例：macOS 正在詢問權限，ISSUE-079）。
  10. **安全**：log 頁、串流與 API 只在本機或已登入時可看（E14）；token 與個資照樣遮蔽（C16）。
  11. **Agent 也照做**：Agent 跑可能超過 2 分鐘的指令時先說預估時間，放背景執行並定期回報看到的 log，不要讓使用者面對一個沒有輸出的終端機。
- **log 規格（符合 OWASP，分析問題時不用另外寫程式）**（使用者要求，2026-12-14：「logging 要符合 OWASP 之類的規範，要夠仔細，要分析問題的時候，可以容易知道，不用再特地寫程式來看」）。依據：OWASP Logging Cheat Sheet（記什麼、記哪些欄位、不能記什麼、怎麼保護）、OWASP Logging Vocabulary Cheat Sheet（安全事件的標準名稱）、OWASP ASVS（應用程式安全驗證標準）的安全日誌與錯誤處理章節、OWASP Top 10:2025 A09（日誌與警示失效，E8）。
  - **本專案 2026-12-14 的現況與缺口**（實際看 `DATA_DIR/logs/`）：
    - 一行文字格式，有時間、等級、run id、模組、函式、行號（好）；但沒有固定的「事件名稱」「結果」「耗時」「對象」欄位，要分析只能 grep 或寫程式。
    - 保存只靠大小輪替（`app.log` 5 MB × 5 份），實際只保留約 11 天（最舊到 12/3），問題晚發現就查不到。
    - 錯誤內容會遺失：例 `Unexpected error communicating with Gemini Notebook: ` 冒號後面是空的（例外的訊息字串是空的，只記了 `str(exc)`）。
    - `errors.log` 有 141 個 traceback，沒有分組，看不出是同一個問題重複 100 次，還是 100 個不同問題。
    - 安全事件（Host 不合、CSRF 擋下、token 錯誤、429）有記成 WARNING，但沒有統一的事件名稱，也沒有獨立的稽核紀錄。
    - 使用者輸入（課程名稱、檔名）直接用 `%s` 寫進文字 log，含換行時會假造出新的一行（log injection；已實測重現，記為 ISSUE-109）。
  - **1. 兩種輸出，同一筆紀錄**：
    - 給人看：終端機與 `app.log` 維持現在的一行文字格式。
    - 給查詢用：同時寫 `app.jsonl`（一行一個 JSON，結構化），所有查詢工具與網頁都讀這個檔；`audit.jsonl` 另存安全與高風險事件（只附加、不輪替刪除）。
  - **2. 每筆紀錄的欄位**（依 OWASP 的「何時、何處、何人、何事、結果」整理；沒有值就省略）：
    - **何時**：`ts`（ISO 8601、UTC、到毫秒，例 `2026-12-14T06:34:19.528Z`；網頁顯示時轉本機時區）。
    - **何處**：`app`、`version`（`git describe`）、`host`、`pid`、`thread`、`module`、`func`、`line`、HTTP 的 `method` 與 `path`（不含查詢字串中的 token）。
    - **串接用的 id**：`run_id`（一次程序執行）、`request_id`（一個 HTTP 或 MCP 請求）、`job_id`（一個背景工作）、`parent_id`（由誰觸發），一個 id 就能撈出整條流程。
    - **何人**：`actor`（`local`、`device:<裝置 id 雜湊前 8 碼>`、`mcp:<用戶端名稱>`、`cli`、`scheduler`），遠端連線加 `source_ip` 與截短的 `user_agent`。
    - **何事**：`event`（固定的事件名稱，見第 3 點）、`category`（`security`／`audit`／`app`／`perf`）、`level`、`message`（一句白話：發生什麼、對誰、結果）。
    - **對象與結果**：`object`（例 `course=115-1_CP90000 lecture=3 artifact=quiz_1`；檔案寫 DATA_DIR 內的相對路徑）、`outcome`（`success`／`failure`／`skip`／`retry`／`blocked`）、`reason`、`error_code`、`http_status`、`duration_ms`、`count`、`attempt` 與 `max_attempts`、`elapsed_s` 與 `timeout_s`。
    - **錯誤**：`error.type`、`error.message`（空字串時改記 `repr(exc)` 與類型名稱，不能留空）、`error.stack`（完整 traceback）、`error.cause`（例外鏈）、`error_id`（給使用者看的錯誤代碼，見第 7 點）。
    - `schema`：欄位格式版本，之後改格式時查詢工具能相容。
  - **3. 要記哪些事件**（OWASP 清單對到本專案；安全事件用 OWASP Logging Vocabulary 的名稱，應用事件用 `領域.動作` 命名）：
    - **身分驗證**：`authn_login_success`、`authn_login_fail`、`authn_login_lock`（429）、`authn_token_created`、`authn_token_revoked`（撤銷裝置）、`session_created`、`session_expired`、`session_use_after_expire`（被撤銷的舊 cookie）。
    - **授權與存取**：`authz_fail`（Host 不合、CSRF 擋下、路徑檢查失敗、未封存就刪除）、`malicious_direct_reference`（路徑穿越嘗試）、`malicious_excess_404`（短時間大量 404）。
    - **輸入**：`input_validation_fail`（422／400，記欄位名與錯誤類型，不記值）、`upload_validation`、`upload_stored`。
    - **過量使用**：`excess_rate_limit_exceeded`（請求頻率、外部額度）。
    - **系統**：`sys_startup`（版本、DATA_DIR、存取模式、啟用的背景工作；不含秘密）、`sys_shutdown`、`sys_crash`（未接住的例外）、log 設定啟動與變更。
    - **高風險與資料變更（寫進 `audit.jsonl`）**：新增、修改、刪除、封存、改代碼（`course.create`、`course.rename`…，附影響筆數）；資料匯入、匯出、還原、備份；設定變更；`confirm=True` 的 MCP 動作（附工具名與參數摘要）；外部帳號登入與登出。
    - **應用流程**（C17 前面各點）：`job.start`、`job.phase`、`job.heartbeat`、`job.retry`、`job.done`、`job.failed`、`job.stalled`、`job.looping`；`ext.call`（外部服務：對象、耗時、狀態、重試）；`http.request`（方法、路徑、狀態碼、耗時）。
  - **4. 不能記的**（OWASP 排除清單）：密碼、token、session id、cookie、API key、連線字串、加密金鑰（需要比對時只記 SHA-256 前 8 碼）；完整個資（email 只留部分，例 `j***@example.com`）；檔案內容、提示詞與 AI 回覆全文（記長度與雜湊，DEBUG 時才記截短的前 200 字）。遮蔽由**中央過濾器**對所有 handler 統一處理（C16 的 token 遮蔽擴充），不靠每次呼叫時記得。
  - **5. 防 log injection**：外部來的字串一律轉義換行與控制字元（`\r`→`\\r`、`\n`→`\\n`），JSON 輸出本身會轉義；每個欄位長度上限（例 2,000 字，超過標 `…(截斷 N 字)`）。
  - **6. 保護與保存**：
    - log 放 `DATA_DIR/logs/`，不在網頁可下載的路徑；資料夾 700、檔案 600（E3）。
    - 依**時間**保存，不只看大小：`app.jsonl` 每天輪替並壓縮、保留 90 天；`errors` 與 `audit` 保留 1 年；資料保留政策統一管理（G5）。
    - `audit.jsonl` 只附加；每行帶上一行的雜湊（雜湊鏈），被改過或刪掉一行時檢查得出來（OWASP 的防竄改建議）。
    - 時間一律 UTC（C15）。
    - log 自己失敗時（磁碟滿、權限錯）要退回寫 stderr 並在網頁顯示警告，不能默默停止記錄。
  - **7. 不用寫程式就能分析**（內建查詢工具，HTTP、MCP、CLI、網頁四個入口都有）：
    - `<專案> logs query --run-id X --job-id Y --event job.failed --level WARNING --since 2h --course 115-1_CP90000`：條件篩選，輸出成表格（時間、事件、對象、結果、耗時、訊息）。
    - `<專案> logs timeline <run_id 或 job_id>`：依時間列出這次執行的每個階段、耗時、重試與錯誤，最後給總結：總耗時、最久的是哪一步、失敗在第幾次、最後狀態、是否被判為卡住或迴圈（C17 第 8 點）。
    - `<專案> logs errors --since 24h`：同類錯誤分組（錯誤類型＋程式位置），列出次數、第一次與最後一次發生時間、一個代表性的 traceback，一眼看出是「一個問題重複 100 次」還是「很多不同問題」。
    - `<專案> logs stats --since 7d`：各事件數量、失敗率、平均與 p95 耗時（例：「Gemini 語音生成平均 3 分 40 秒、p95 6 分鐘」），也用來校正 `expected_seconds`。
    - `<專案> logs security --since 7d`：只看安全事件（登入失敗、429、CSRF、路徑穿越嘗試）。
    - 每個指令都有 `--format table|json|md`，`md` 可以直接貼給 Agent 或寫進 ISSUE。
    - 網頁「紀錄」頁提供同樣的篩選、時間線、錯誤分組與統計；MCP 提供 `query_logs`、`get_timeline`、`get_error_groups`，Agent 分析問題時直接查。
    - **錯誤代碼**：使用者看到的錯誤訊息附代碼與 run id（例「發生錯誤（代碼 E-7F3A，run a8ea6ab6）」），代碼就是那筆 log 的 `error_id`，`logs query --error-id E-7F3A` 直接找到完整內容。
    - 文件附幾個 `jq` 範例，給臨時想查的人用。
  - **8. 訊息品質規則**（code-review-guard 與測試檢查）：
    - 每則訊息要寫「發生什麼＋對誰＋結果」，不能只有「失敗」「error」。
    - 例外一律 `exc_info=True` 並記 `error.type`；`str(exc)` 是空的時候記 `repr(exc)`。
    - 同一則訊息短時間大量重複時合併成「已重複 37 次（60 秒內）」，避免洗版；但計數照樣交給迴圈偵測（C17 第 8 點）。
    - 等級用法固定：DEBUG 細節、INFO 正常流程、WARNING 不正常但可繼續、ERROR 失敗、CRITICAL 系統無法繼續；可在網頁對單一模組暫時調成 DEBUG，不用重開伺服器。
  - **9. 測試**：每行 `app.jsonl` 都是合法 JSON 且有必填欄位；遮蔽測試（token、cookie、密碼不會出現）；injection 測試（課程名稱含換行仍是一行）；事件覆蓋測試（錯誤登入一定產生 `authn_login_fail`、刪除課程一定寫進 `audit.jsonl`）；雜湊鏈被改一行時檢查會失敗；`logs timeline`、`logs errors` 用固定的 fixture log 檢查輸出。
  - **建議母版**：`config/logging_setup.py` 範本加 JSON 輸出、欄位規格、中央遮蔽與轉義、時間輪替；`--with api` 附 `logs` 查詢指令、HTTP、MCP 與網頁「紀錄」頁；`docs/standards/coding/observability.md` 收錄本節；`CODING_PRINCIPLES.md` §0.4 改成指向它。
- **測試**：假時鐘測卡住偵測（沒心跳超過門檻 → stalled）；同一訊息重複且進度不動 → looping；心跳在跳且進度前進 → 不誤判；SSE 串流在新 log 出現後送出、斷線重連不重複；重試迴圈到上限一定停止；同錯誤重複 N 次停止；`/api/logs` 不含 token；每個外部呼叫都有逾時參數（可用靜態檢查找沒帶 timeout 的 `requests`／`httpx`／`subprocess.run`）。
- **建議母版**：`config/logging_setup.py` 範本加 `track()`／心跳工具；`--with db` 附 `activity` 資料表與看門狗；`--with api` 附 `/api/activity`、`/api/logs` 與兩者的 SSE 串流、MCP 工具（含 `since` 游標）、網頁「執行狀態」元件與全域狀態列；`code-review-guard` 對沒有逾時的外部呼叫、沒有上限的 `while True` 重試提出警告。
- **出處**：使用者要求（2026-12-14）、ISSUE-035、038、054、079、097、CODING_PRINCIPLES §0.4、`config/logging_setup.py`；note-studio ISSUE-050、065。

### C18. CRUD 規範

- **為什麼**：本專案很多 bug 都是某一種資料的新增、修改或刪除沒做完整：重新掃描把已存的欄位清空（ISSUE-006 的 source_id、ISSUE-014 的勾選）、兩門課代碼相同互相覆蓋（ISSUE-037）、刪除課程後資料庫與畫面殘留舊狀態（ISSUE-034）、刪除直接移除學習紀錄（ISSUE-065）、改代碼漏改其他資料夾與狀態（ISSUE-067）。使用者也要求模板加入 CRUD 測試（A4）。下面寫成可以直接放進母版 `docs/standards/coding/crud.md` 的樣子。
- **CRUD 是什麼**：Create（新增）、Read（讀取）、Update（修改）、Delete（刪除），每一種資料（資源）的四種基本操作。規範的目的是讓每種資料的四種操作在三個入口（HTTP、MCP、網頁）都一致、完整、可測。
- **1. HTTP 對應**：
  - 新增：`POST /api/<資源>` → 201，回傳新資料（含 id）。會花錢或額度、或可能重送的，接受 `Idempotency-Key`（C8）。
  - 列表：`GET /api/<資源>` → 200；沒有資料時回空陣列，不是 404；要有分頁（`limit`、`offset` 或 cursor）、篩選與排序的固定參數名。
  - 單筆：`GET /api/<資源>/{id}` → 200，不存在回 404。
  - 修改：`PATCH /api/<資源>/{id}` 只改有傳的欄位（預設用 PATCH）；`PUT` 只用在「整筆取代」的情境。
  - 刪除：`DELETE /api/<資源>/{id}` → 200（回傳影響摘要）或 204；重複刪除行為要一致（建議回 404）。
- **2. MCP 對應**：`list_<資源>`、`get_<資源>`、`create_<資源>`、`update_<資源>`、`delete_<資源>`（或 `archive_`）；會改資料的一律有 `confirm`，未確認時回傳「會做什麼」（C14）。
- **3. 網頁對應**：新增與修改用表單（路徑用選的，A7）；刪除前用頁內確認對話框（D3）顯示會影響什麼；操作後畫面上所有相關區塊都要更新（ISSUE-036 只更新了一塊）。
- **4. 狀態碼與錯誤**：驗證失敗 422（或 400）；不存在 404；衝突 409（唯一鍵重複、狀態不允許，例：未封存就刪除）；未登入 401、權限不足 403；過大 413。錯誤類型決定狀態碼、統一錯誤格式（C3），訊息寫給使用者看。
- **5. 新增的規則**：驗證在 domain／service 層做（不是只在前端）；有唯一鍵的資料先檢查衝突，**不可以默默覆蓋既有資料**（ISSUE-037：學期前綴讓兩門課代碼相同，新課覆蓋舊課並繼承舊筆記本）；回傳建立的完整資料。
- **6. 修改的規則**：
  - **沒傳的欄位不清空**：重新掃描或部分更新時，保留原本的值（ISSUE-006、014）；要清空必須明確傳 null。
  - 多個程序可能同時改同一筆時，用 `updated_at` 或版本號做樂觀鎖，衝突回 409；檔案類資料用 C11 的鎖。
  - **改識別碼（rename）是最危險的修改**：列出所有引用它的地方（資料表、資料夾名稱、檔名前綴、狀態檔、偏好鍵、遠端資源），先預覽、執行中的工作要先擋、失敗要能回滾（ISSUE-067 的完整清單）。
- **7. 刪除的規則**：
  - 預設**封存**，不是刪除；只有已封存的才能刪除（否則 409）（ADR-014）。
  - 刪除前預覽影響範圍（幾張表、幾筆、哪些檔案）並要求確認；完成後回報實際移除的數量（ISSUE-065 回報 8 張表的筆數）。
  - 檔案移到 `DATA_DIR/deleted/` 而不是直接刪（G5）；使用者自己的原始檔案永遠不動。
  - **清乾淨所有相關狀態**：關聯資料表、偏好設定鍵、前端快取與全域變數、背景工作（ISSUE-034）。
- **8. 讀取的規則**：列表與單筆用同一套欄位名稱（ISSUE-020、055、056 都是前端讀錯欄位名）；回應形狀寫進 OpenAPI 並產生前端型別（D5）；只回傳該使用者可以看的資料（多人時，E8 A01）。
- **9. 記錄**：每次新增、修改、刪除都記 INFO log（資源、id、操作者、影響筆數），刪除與改識別碼記在可查的歷史紀錄。
- **10. 測試矩陣**：每種資源 × 每種操作至少測：成功、不存在（404）、格式錯誤（422）、衝突（409）、未授權（401／403）；刪除另測「未封存被拒」「關聯資料一起清掉」「檔案移到 deleted」；修改另測「沒傳的欄位不變」。三個入口各測一次結果一致。可由 OpenAPI 自動產生骨架（A4 的 `crud` 選項）。
- **出處**：ISSUE-006、014、020、034、036、037、055、056、065、067、ADR-014、核心規則 13、簡報 p.38 ④。

### C19. 設計模式規範檔

- **為什麼**：本專案實際用到的設計模式都寫在簡報附錄 C（原本的概念 vs 我們的做法），但母版沒有一份規範告訴新專案「什麼時候用哪個、範本怎麼規定」。下面寫成可以直接放進母版 `docs/standards/coding/patterns.md` 的樣子。
- **轉接器模式（Adapter，GoF 1994）**
  - **是什麼**：外部工具介面不合時，加一層把它包成我們要的樣子。
  - **何時用**：所有外部世界（外部 API、資料庫、瀏覽器、本機模型、檔案格式）。
  - **範本規則**：一律放 `adapters/`；外部錯誤在這層轉成自己的錯誤類型；外部服務改版只改這一層（C7）。
  - **反模式**：在 services 裡直接呼叫第三方套件。
- **儲存庫模式（Repository，Fowler 2002）**
  - **是什麼**：把讀寫資料庫的事集中在一處，業務邏輯把它當成「一堆物件的集合」。
  - **範本規則**：介面用 `typing.Protocol` 定義在 `domain/`，SQLite 版實作在 `adapters/db/`；services 裡看不到任何 SQL；測試可以換成記憶體版。
  - **反模式**：services 直接用 session 查詢。
- **依賴反轉＋依賴注入＋組合根（SOLID 的 D；Fowler 2004）**
  - **是什麼**：重要的流程只依賴「插座規格」（Protocol），真的插頭在啟動時才插上。
  - **範本規則**：只有 `entrypoints/composition.py` 組裝服務（C2）；三個入口共用；測試用 overrides 換假的；不用 DI 框架。分層方向由 code-review-guard 檢查。
  - **反模式**：模組內部自己 `load_config()` 或自己 new 外部 client（C1、ISSUE-001）。
- **組合優於繼承（GoF）**
  - **是什麼**：用「裝零件」取代「一層層繼承」。
  - **範本規則**：新功能把服務物件放在屬性上；Mixin 上限 0（C4）。本專案的教訓：AI 為了把檔案拆小引進 29 個 Mixin，造成難追的耦合，之後分三次還清。
  - **反模式**：用 Mixin 或多重繼承拆大檔。
- **工作佇列／生產者–消費者**
  - **是什麼**：工作先排隊，背景依序處理；前台不用等。
  - **何時用**：任何超過幾秒、會被額度限制、或可能失敗要重試的工作。
  - **範本規則**：見 C6（狀態只存資料庫、明確的狀態集合、重試上限與冷卻、啟動時救回、品質不合格隔離）與 C17（心跳與卡住偵測）。
- **冪等鍵（IETF Idempotency-Key 草案）**
  - **是什麼**：同一把鑰匙重送幾次，結果都和第一次一樣。
  - **何時用**：會花錢或額度、會建立資料、使用者可能重按或網路可能重送的請求。
  - **範本規則**：見 C8；靜態網頁＋Apps Script 用 `batch_id` 去重（G7）。
- **原子寫入＋鎖**
  - **是什麼**：先寫暫存檔再換名，正本不會壞一半；多個程序同時改還要加鎖。
  - **範本規則**：見 C11（三者的差別）。
- **分層／六角形／整潔架構（Ports and Adapters、Clean Architecture）**
  - **是什麼**：核心不知道外面用了什麼工具；外部經「埠」（Protocol）與轉接器接進來。
  - **範本規則**：五層 `entrypoints → adapters → services → domain → config`，config 是唯一讀環境變數的地方；呼叫核心的一側叫 entrypoints，被核心使用的一側叫 adapters（簡報附錄 C-27～C-29）。這是參考三種架構調整而成，不是正式標準，文件要寫明。
- **出處**：簡報附錄 C-9～C-16、C-27～C-29；ADR-022；SPEC-033、037。


### C20. 瀏覽器自動化讀取 AI 回覆的完成判斷與重試

- **為什麼**：母版 RULE-CODE-090～097 已涵蓋登入、選擇器集中、DOM 快照、看門狗，但沒有規定「怎麼判斷 AI 網頁已經回答完」與「失敗後怎麼重試」。本專案因此反覆發生：回覆在串流中途就被讀走（缺結束標記）、背景視窗讀剪貼簿失敗改讀 `pbpaste`（可能是使用者自己的內容）、單一步驟逾時就整章失敗、每章保留視窗 180 秒（ISSUE-111～114）。
- **建議母版**（加進 `docs/standards/coding/browser_automation.md`）：
  1. **完成判斷三條件**同時成立：生成指示器消失、最後一則回覆文字連續數秒不變、含結束標記；取不到送出前的回覆數就中止，不可當成 0。
  2. **不用系統剪貼簿當內容來源**：在頁面內讀回覆節點，或攔截串流回應；剪貼簿只當最後手段，且要和 DOM 文字比對開頭與長度一致。
  3. **每步有限次重試**：暫時性錯誤重送、截斷就開新對話重送，超過上限才標失敗並移到 `needs_review/`（RULE-AI-003）；提供「從斷點重試」的 API／MCP 工具。
  4. **批次不開視窗**：批次一律自動關閉分頁；保留視窗只用在手動單章測試。
  5. **測試素材**：假頁面要能模擬「回覆分段出現」「指示器提早消失」「剪貼簿丟例外」；每次真實失敗的 DOM 快照去識別化後轉成 fixture（RULE-CODE-096、097）。
- **放哪裡、怎麼驗收**：`browser_automation.md` 新增 RULE-CODE-098～099；母版的瀏覽器 adapter 範本附「完成判斷」與「重試」的參考實作與測試。
- **出處**：ISSUE-107、111、112、113、114、115；`adapters/gemini/response_mixin.py`、`response_reader.py`、`adapters/note_driver_factory.py`。

## D. 網頁前端

### D1. 嚴格 CSP `script-src 'self'`：用 `data-on-*` 取代 inline 事件

- **為什麼**：AI 產出的內容可能夾帶程式（提示注入，E6）。只要頁面允許 `'unsafe-inline'`，跳脫漏一處就會被執行；拿掉後，即使漏了瀏覽器也不會執行（第二道防線）。ISSUE-080 也顯示 inline `onclick='f(${JSON.stringify(x)})'` 在資料含單引號時會壞掉，甚至讓資料變成程式碼。
- **本專案的做法**（ADR-019、SPEC-030，共改寫 249 個 inline 事件；改寫時順帶找到一個沒跳脫的按鈕，即 ISSUE-080）：
  - HTML 不寫 `on<事件>=` 與 inline `<script>`。按鈕寫 `data-on-click="函式名(參數)"`，也有 `data-on-change`／`-input`／`-keydown`／`-submit`；按鍵篩選 `data-on-key="Enter"`、`"Mod+Enter"`。
  - `static/studio-actions.js` 用事件委派與**受限文法**解析：只能呼叫頁面用 `function 名稱` 宣告的全域函式，且不能是瀏覽器內建函式（原始碼是 `[native code]` 的，例如 `eval`、`fetch`、`setTimeout`、`alert`、`open`）；參數只能是字面值、`this.value`／`this.checked`／`this.dataset.x`、`event`，以及 `event.stopPropagation()`／`preventDefault()`。需要運算式就寫成具名小函式。不用 eval。
  - 必須最早執行的（配色與深淺模式初始化）放到 `studio-boot.js`，在 `<head>` 同步載入，避免畫面閃。
  - 主畫面 CSP：`default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'self'`，加 `X-Content-Type-Options: nosniff`、`Referrer-Policy: no-referrer`（`SecurityHeadersMiddleware`）。程式產生的獨立 HTML（心智圖、報告）另給自己的 CSP（SPEC-030 R6）。
  - `tests/test_strict_csp.py`：擋 `onclick=`、inline `<script>`、呼叫不存在的函式；用 Node 跑解析器確認它不會執行程式碼。e2e 監聽 CSP 違規（F5）。
  - Playwright 測試不要用字串版 `wait_for_function`（嚴格 CSP 下會被當成 eval 擋掉）。
- **建議母版**：網頁範本預設這組 CSP 與 `studio-actions.js`（改名為通用的 `actions.js`）、`boot.js`，附 `test_strict_csp.py` 範本；`taste_design.md`／`fastapi_mcp.md` 寫明禁止 inline。
- **出處**：ADR-019、SPEC-030 R1–R7、ISSUE-046、080；延續私人 repo 2026-12-01、2026-12-02。

### D2. 嚴格 CSP `style-src 'self'`：用 `data-style` 取代 inline 樣式

- **本專案的做法**（ADR-021、SPEC-031 R18）：
  - 275 個 `style=` 改成 class（靜態）或 `data-style="prop:value"`（動態）；`<head>` 裡的 `studio-styles.js` 以 CSSOM（`el.style.setProperty`）套用，只接受頁面用到的屬性白名單，拒絕 `url()`／`@import`。
  - 動態產生的樣式表改用 constructed stylesheet：`new CSSStyleSheet()`＋`document.adoptedStyleSheets`。
  - 不採用的替代方案與理由：utility class 加 `!important` 會讓 JS 的 `el.style.display` 失效；nonce 在靜態檔無法使用。
  - e2e 曾抓到「自訂配色用 `<style>` 失效」。
- **建議母版**：網頁範本附 `styles.js`（data-style 套用器）並預設 `style-src 'self'`；新專案從第一天就不寫 inline 樣式，比事後改 275 處省事。
- **出處**：ADR-021 §1、SPEC-031 R18；延續私人 repo 2026-12-02。

### D3. 禁用 `prompt/confirm/alert`，改用頁內對話框

- **真實案例（ISSUE-076，全專案共 38 處要改）**：Claude 桌面 App 的內建瀏覽器對 `prompt()` 直接拋錯、`confirm()` 一律回傳取消、`alert()` 不顯示，按鈕「按了沒反應」；平常用 Chrome 都正常，所以一直沒發現。
- **做法**：`askText`（文字輸入，Enter 確認、Esc／點背景取消並回傳 null）、`askConfirm`、`askPick`（下拉選擇，要選的就不要讓人打字）、`showToast`（取代 alert），共用 `.modal` 樣式。`tests/test_no_native_dialogs.py` 掃描全部 `static/*.js`，出現 `prompt(`、`confirm(`、`alert(` 就失敗。
- **對話框版面（ISSUE-074）**：內容太長時按鈕跑出畫面；對話框要 `max-height: calc(100dvh - 32px)`＋直向 flex，文字區 `overflow-y: auto; min-height: 0`，按鈕列 `flex-shrink: 0`。
- **建議母版**：網頁範本內建這四個函式與樣式、`test_no_native_dialogs.py`、`test_confirm_dialog_scroll.py`。
- **出處**：ISSUE-074、076；延續私人 repo 2026-11-30。

### D4. 不可信內容的顯示工具組

- **真實案例（ISSUE-046）**：有人在 PDF 或網頁藏指令 → AI 讀了之後在報告裡產生「點我」連結 → 連結其實是 `javascript:` 程式，呼叫本系統的「刪除課程」→ 使用者點下去課程被刪。前端有 59 處顯示 AI 產出的地方可能中招。原因：Markdown 轉換沒過濾連結 scheme、`escHtml` 不處理引號（瀏覽器先解碼屬性實體再執行 inline handler）、沒有 CSP。
- **工具組**（`static/studio-escape.js`）：
  - `escHtml(s)`：跳脫 `& < > " '` 五個字元（少了引號就會出事）。
  - `jsAttr(value)`：先 JSON 字串化再 HTML 跳脫，放進 `data-on-*` 參數。
  - `safeHttpUrl(raw)`：只允許 http／https 的外部連結。
  - 後端 `markdown_fragment()`：先跳脫原始 HTML，再轉 Markdown，連結 scheme 只保留 http／https／mailto／相對路徑。
- **AI 產生的整頁 HTML 放沙箱**（ADR-016）：學習網頁只經專用路由提供，CSP 為 `default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data: blob:; connect-src 'none'; form-action 'none'; base-uri 'none'`；工作室用帶 `sandbox` 屬性的 iframe 顯示；網頁裡的 localStorage 換成記憶體版（`site-storage-shim.js`），進度只經 `postMessage` 回傳，且只接受來源是該 iframe、值都是字串、總長 ≤ 2 MB 的訊息；一般下載路由對這類檔案一律以附件下載。
- **建議母版**：網頁範本內建 `escape.js` 與 `markdown_fragment()`；`fastapi_mcp.md` 寫「凡是顯示 AI 或外部來源內容的地方，一律經這些函式」；附沙箱檢視路由範本給會顯示 AI 產生 HTML 的專案。
- **出處**：ADR-013、ADR-016、ISSUE-013、046、簡報 p.24。

### D5. 無建置的型別與契約工具鏈

- **為什麼**：本專案前端是 55 支原生 JS（不打包、不建置），拆檔時漏搬函式、呼叫不存在的名稱都要等到使用者點了才發現。全域型別檢查一次找到 4 個真的錯誤：字型選單壞掉、手寫筆記永遠存到第 1 頁、課程重新整理與講次切換從沒執行（ISSUE-086）。
- **做法**：
  - 每支腳本第一行 `// @ts-check`，加進 `jsconfig.json`；用到其他檔的全域函式在 `static/types/globals.d.ts` 宣告；`pnpm exec tsc -p jsconfig.json` 只做型別檢查、不產生檔案（`package.json` 只有 TypeScript 一個開發依賴）。
  - `scripts/js_global_check.py`＋`jsconfig.all.json`：把所有腳本當成一個程式檢查，未知名稱（TS2304／2552）、未知模組（TS2307）、參數數量錯誤（TS2554／2555）視為錯誤；其他型別提示只計數並設上限（C4）。
  - `scripts/gen_api_types.py`：從 FastAPI 的 OpenAPI 產生 `static/types/api.d.ts`，前端用伺服器真實的請求與回應形狀；後端改了前端立刻報錯；`--check` 過期就失敗。產生檔排除在行數與註解審查外（`[quality] exclude_paths`）。
  - 純函式（動作解析、記憶強度、心智圖版面、離線快取……）抽成 ES module，在 `tests/js/*.test.mjs` 用 `node --test` 測；Python 測試在有 Node 時呼叫，沒有就跳過。
- **建議母版**：網頁範本附 `jsconfig.json`、`jsconfig.all.json`、`package.json`（TypeScript）、`globals.d.ts`、上面兩支腳本與 `tests/js/` 範例；CI 加 `tsc` 與兩支腳本的 `--check`（F2）。
- **出處**：SPEC-031 R16–R17、SPEC-032 R13、SPEC-037 R5、ISSUE-086；延續私人 repo 2026-12-02。

### D6. 載入效能

- **做法**：
  - **script 由伺服器合併**（ADR-023）：`index.html` 中 `<!-- bundle:start -->`…`<!-- bundle:end -->` 之間的一般 script，由伺服器依序合併成 `/static/bundle.js?v=<內容雜湊>`，不建置、不改原始檔；請求數 61 → 4。必須最早執行的與 ES module 放在區塊外。代價：任何一支頂層出錯會讓後面的停止（e2e 監聽 `pageerror` 把關）；頂層程式不要用 `typeof` 檢查後面才宣告的 `let`／`const`。
  - **帶版本的靜態檔長期快取**：網址帶內容雜湊 `?v=` 的回應設 `immutable`，不帶版本的照舊 `no-cache` 重新確認（母版已有 `NoCacheStaticFiles`，缺的是 `?v=` 與 immutable）。
  - **選擇性 gzip**：文字回應壓縮，圖片、PDF、Range 請求不壓（`http_gzip.py`）。
  - **大型函式庫用到才載入**：pdf.js 改成第一次開 PDF 才 `import()`，首頁從 3.1 MB 降到 1.4 MB（ISSUE-099）；e2e 檢查首頁沒有載入 pdf.js。
  - **最小化**：bundle 以 rjsmin 壓縮（gzip 181 → 146 KB）。
  - 圖示與字型放進 `static/vendor/`（附 LICENSE），完全離線也能顯示；中文字型依 Unicode 範圍切小檔，只載入用到的字（ADR-009）。
- **建議母版**：網頁範本內建 bundle 合併、`?v=` 版本與 immutable、選擇性 gzip；`taste_design.md` 或 `modern_web_guidance.md` 寫「大型函式庫延遲載入」。
- **出處**：ADR-009、ADR-023 §2、SPEC-032 R12、SPEC-033 R11、ISSUE-099、`tests/test_load_speed_032.py`。

### D7. 共用狀態元件、`apiFetch`、第一次使用與未登入畫面

- **共用狀態元件**（`static/studio-states.js`）：讀取中、逾時、錯誤、空白四種畫面，每種都有下一步按鈕或重試；`fetchJson(url, init, timeoutMs)` 有逾時；`showLoadError(el, err, retryCall)`。主要清單都用它，不會永遠停在「讀取中…」。
- **`apiFetch` 包裝**（ISSUE-024）：讀取類（GET）失敗自動重試 1 次；仍失敗就在頂端顯示「伺服器沒有回應」與「重新整理」；寫入類**絕不自動重試**（避免送兩次）。
- **第一次使用**（SPEC-035、ISSUE-097）：全新安裝（沒有資料、沒登入外部服務）時每個區塊都要顯示說明與下一步按鈕（例：「加入課程」），不能停在「讀取中…」；外部服務未登入時 API 回 200 `{"signed_in": false}`（不是錯誤，主控台不會出現紅字），頁面顯示「尚未登入」與登入按鈕。原因是所有瀏覽器測試都先放了資料，所以沒抓到；`tests/e2e/test_first_run_e2e.py` 在空白安裝走過每一頁。
- **新手引導卡與倒數**：額度等待有倒數顯示（SPEC-037 R1）。
- **建議母版**：網頁範本附 `states.js`、`apiFetch`、空狀態範例與 `test_first_run_e2e.py` 範本；規則「新功能在空白安裝下也要能用」。
- **出處**：SPEC-031 R14、SPEC-035 R3–R4、SPEC-037 R1、ISSUE-024、097；延續私人 repo 2026-11-22「前端三件套」。

### D8. 無障礙基本要求

- **本專案的標準**：
  - 每個可見輸入欄位都有標籤（`<label for>` 或 `aria-label`），曾有 21 個沒有（ISSUE-099）。
  - 所有互動元素可用 Tab 到達且有可見焦點框。
  - 深淺主題的主要文字、次要文字、按鈕、標籤對比都 ≥ 4.5:1（`tests/e2e/contrast_failures.js` 在瀏覽器內計算）。
  - 觸控裝置上可點元素至少 44×44 px（`@media (pointer: coarse)`）。
  - 狀態不只靠顏色：工作狀態、紅黃綠標示同時有文字或符號。
  - 手機底部列可以捲動時，在還有按鈕的那一邊顯示漸層提示（SPEC-034 R7）。
- **建議母版**：`taste_design.md` 列這 6 條；e2e 範本內建欄位標籤、焦點框、對比檢查；可選的 axe 掃描見 A4。
- **出處**：SPEC-031 R15、SPEC-032 R14–R16、SPEC-034 R7、SPEC-036 R7、ISSUE-099。

### D9. RWD 與瀏覽器的坑

- **桌面上模擬手機尺寸（ISSUE-026）**：Media Query 比對的是整個瀏覽器視窗，不是容器；在 1440 px 的視窗把容器縮成 416 px，手機樣式不會觸發。改用雙軌選擇器：`@media (max-width: 680px)` 和 `[data-device="iphone"]` 套同一組樣式；或用容器查詢 `@container`。平板與窄欄以 `@container` 與自動換行、折疊處理，避免固定高度造成重疊。
- **sticky 失效（ISSUE-029）**：`html, body { overflow-x: hidden }` 會讓 body 變成捲動容器，sticky 改成相對 body 固定而失效；改用 `overflow-x: clip`，並在規則旁加註解。
- **Safari 側欄露出一段（ISSUE-031）**：Safari 對 `100vh` 的計算和實際可見範圍不同；全高元素改成 `position: fixed; top: 0; bottom: 0`，不要用 `vh`＋sticky，也不要用填色遮掩。Playwright 用 Chromium 與 WebKit 在頁首、頁中、頁尾量側欄上下邊界。
- **換頁動畫卡頓（ISSUE-032）**：View Transitions 會把固定側欄另外截圖，新頁沿用舊捲動位置，兩張截圖對不上；改成腳本控制淡出、回頂、浮上；`scrollbar-gutter: stable` 避免左右位移；不要對固定側欄設 `view-transition-name`。
- **原生 `<select>` 在 macOS 會變成系統預設深色或白底選單**，和頁面風格不一致；用自訂的下拉 Popover（ISSUE-040）。
- **同類元件的動畫與語彙一致**：共用 CSS Motion Tokens（`--dur-hover`、`--dur-slide`、`--ease`），同一設計語彙不混用 emoji（母版已部分採用）。
- **建議母版**：`modern_web_guidance.md` 加「已知瀏覽器坑」一節，逐條寫上面的現象、原因與正確寫法；e2e 範本加 WebKit 的側欄邊界量測。
- **出處**：ISSUE-026、029、031、032、040；延續私人 repo 2026-11-15。

### D10. PWA、離線與手機

- **做法**：
  - `sw.js` 網路優先：有網路拿最新，斷線用快取；兩個快取各有上限（頁面與資料 300 筆、PDF 與圖片等檔案 40 筆），舊的先刪。
  - 寫入、登入、額度相關的請求永遠不快取；伺服器回 401（裝置被撤銷）時清空快取，私人資料不留在失去權限的手機上。
  - iPhone 只在 HTTPS 下允許 Service Worker：本機服務用 `tailscale serve` 取得 HTTPS（README 寫明）。
  - token cookie 只在 https 連線時加 `Secure`，http 的 Tailscale 也能用（SPEC-032 R19）。
  - 音檔播放設定 Media Session（標題、播放／暫停、前後跳），鎖定畫面可控制（SPEC-031 R26）。
  - `manifest.webmanifest`＋192／512 圖示。
  - Safari 跨裝置測試時，靜態資源帶 `?v=` 避免用到舊版 JS／CSS（D6）。
- **建議母版**：網頁範本附 `sw.js`（含上限、不快取清單、401 清快取）、manifest、Media Session 範例；`LOCAL_AI_ENVIRONMENT.md` 加「手機透過 Tailscale 存取本機服務」一節。
- **出處**：SPEC-031 R19、R26、SPEC-032 R18–R19、SPEC-033 R13、簡報 p.11、附錄 C-19。

### D11. 檔案與資料夾選擇器範本

- **做法**（`services/folder_browser.py`＋網頁挑選器）：
  - 只能瀏覽允許的根目錄（家目錄、資料資料夾中使用者會用的部分，例如 study 與 scratch）；「上一層」停在最接近的允許根目錄；DATA_DIR 本身與 `db/` 不開放（ISSUE-078）。
  - **macOS 隱私詢問會卡住**（ISSUE-079）：程式第一次列出 `~/Desktop`、`~/Documents`、`~/Downloads` 時系統會先問使用者，沒回答前呼叫會停住。起始畫面不列這三個捷徑的內容（等使用者點進去才讀）；網頁先顯示「讀取中…」，15 秒沒回應就中止並說明可能是 macOS 正在詢問權限。
  - 列出資料夾時的計數規則要和實際加入時一致（ISSUE-091：挑選器只數第一層 PDF，標準結構的課程資料夾因此選不到）。
  - 需要子資料夾的動作要提供子資料夾選單（含「＋ 新增資料夾…」），不能讓使用者送出必定失敗的請求（ISSUE-077）。
- **建議母版**：網頁範本附資料夾挑選器（後端服務＋前端元件），預設上面的允許根目錄與起始畫面規則；配合 A7「路徑一律用選的」。
- **出處**：ISSUE-077～079、091、PROJECT_RULES。

### D12. 版面參考線複製完整路徑、版面拖拉微調模式

- **為什麼（使用者原話）**：「目前參考線只有 child 名字，分析時還要花時間找」；「有些用文字描述，還不如使用者拖動、拉動等直接調整」。
- **本專案已實作**：
  - `static/studio-layout-guides.js`：開啟參考線後畫出有標籤的框，點框線複製**完整路徑**到剪貼簿，含視口與父層，例如 `[desktop 1440px] section#view-study > div#splitStage > div#panelReports > button (112x32)`，Agent 一次就能定位。
  - `static/studio-layout-tune.js`：使用者直接拖拉調整版面，依桌面／平板／手機各自記憶尺寸、吸附 8 px 網格，一鍵複製微調規格（Copy Layout Diff）貼給 Agent，取代用文字反覆描述排版。
- **建議母版**：網頁範本附這兩個開發輔助工具（只在開發模式或設定開啟時出現），`taste_design.md` 的 UI 回饋流程寫「用參考線路徑與 Layout Diff 回報」。
- **出處**：延續私人 repo 2026-11-15 兩列；本專案的兩支腳本。

### D13. 平板、觸控與 Apple Pencil

- **使用者原話**：「所有功能，都要支援平板和手機，iPad 需支援 Apple Pencil。」
- **本專案已實作**：觸控裝置放大熱區、拖曳把手加 `touch-action: none`、無鍵盤裝置有按鈕入口；`static/studio-pencil.js` 偵測 `pointerType === 'pen'` 時自動落筆書寫或螢光筆（即使模式是關閉），手指維持捲動與雙指縮放；平板斷點（641～900 px）側欄自動收合成圖示列。
- **母版目前**：`pointer: coarse` 觸控區已納入 v3.6.0（私人 repo 原建議 ≥ 36 px，母版採用時提高為 44 px，和 D8 一致）；Apple Pencil 仍待決定。
- **建議母版**：網頁範本附 `pencil.js` 範例（筆與手指分流）；`taste_design.md` 規定「所有功能三種裝置都能用、無鍵盤也能操作」。
- **出處**：延續私人 repo 2026-11-15；`studio-pencil.js`；2026-12-14 Antigravity 對話摘要。

### D14. 連本機周邊服務預設關閉，端到端測試要在沒開周邊時也跑

- **真實案例（ISSUE-102）**：網頁一打開就連 ESP32 Bridge（`ws://127.0.0.1:8765`），沒有 Bridge 時瀏覽器把連線失敗寫進主控台——這是瀏覽器自己寫的，JavaScript 的 `onerror` 擋不掉。開發的 Mac 一直開著 Bridge，所以本機測試全過；CI 的乾淨機器上 e2e 連續紅燈 4 次（包含簡報的推送）沒人發現。
- **規則**：網頁要連本機其他服務時預設不連線，由設定頁的開關（偏好設定，預設 off）啟用；關閉時關掉連線並停止重試。CSP 的 `connect-src` 只加入那一個精確位址（`ws://127.0.0.1:8765`，不用 `ws:` 或 `*`），周邊服務本身也只綁 127.0.0.1 並檢查 Origin（ADR-028）。驗收端到端測試時，要在**沒開**這些本機服務的環境也跑一次（CI 就是這種環境，所以要看 CI，F3）。
- **建議母版**：`web/fastapi_mcp.md` 加這條；e2e 範本預設「主控台錯誤 0」，讓這類問題在 CI 一定被抓到。
- **出處**：ISSUE-102、ADR-028、SPEC-038、簡報附錄 B-7。

### D15. 靜態 Demo 版與 GitHub Pages

- **做法**：
  - `scripts/build_demo.py`：讀真實的 `static/index.html`，把所有樣式與腳本內嵌，加上攔截 `window.fetch` 的 `scripts/demo/demo-mock.js`、虛構資料 `demo-data.js`、覆寫 `demo-overrides.js`，以及產生的講義 PDF 與短音檔，輸出不需伺服器的單檔示範頁；操作只存在瀏覽器，不會連到外部服務。只維護一套 UI。
  - `.github/workflows/pages.yml`：在 CI 產生示範頁並部署（不再提交 1.4 MB 的產生檔，SPEC-035 R8）；只在公開 repo 執行；`deploy-pages` 偶爾回「Deployment failed, try again later」，失敗時等 30 秒重試一次。
  - `docs/index.html` 當入口（否則 Pages 根路徑 404）；`docs/.nojekyll`（否則 Jekyll 把文件裡的 `{{` 當 Liquid 樣板而失敗，ISSUE-081）。
  - Demo 也要內嵌所有 ES module，否則線上會有 `/static/xxx.js` 404（2026-12-14 Antigravity 對話）。
  - 簡報（`docs/presentation/index.html`）也一起部署，封面放可點的 Demo 連結。
- **建議母版**：網頁範本附 `build_demo.py` 骨架、`scripts/demo/` 三個檔案範本、`pages.yml`（含重試）、`docs/index.html`、`docs/.nojekyll`；`tests/test_dev_tooling.py` 範本檢查重試步驟存在。
- **出處**：SPEC-035 R8、ISSUE-081、2026-12-14 對話摘要；延續私人 repo 2026-11-22。

## E. 資安

### E1. 請求防護中介層（CSRF 與大小上限）

- **真實案例（ISSUE-083）**：只有 Host 檢查與 CORS，沒有檢查 Origin／Sec-Fetch-Site；沒有 body 的 POST 不需要 JSON content-type，屬於「簡單請求」，任何網站的表單都能觸發。原本以為只在本機不需要，但任何網頁都能對 `127.0.0.1` 送請求——23 個會改資料或花額度的端點都受影響。
- **做法**（`entrypoints/http_guard.py` 的 `RequestGuardMiddleware`，純 ASGI）：POST／PUT／PATCH／DELETE 若帶 `Origin`（`null` 視為跨站）或 `Sec-Fetch-Site`，必須是同站或 `HTTP_ALLOWED_ORIGINS` 內，否則 403；沒有這些標頭的非瀏覽器用戶端（CLI、MCP、Open WebUI 伺服器端、curl、測試）照常。JSON 請求 2 MB、上傳 100 MB，以串流位元組計算，超過回 413。新增端點不用另外處理；要開放給其他來源時加進設定，不要關掉檢查。用來源檢查而不是一次性驗證碼，因為 MCP 等程式也要能呼叫。
- **建議母版**：母版 `api_extras_pack` 已有 CSRF 的部分，請確認它涵蓋「沒有 body 的 POST」「`null` origin」「`Sec-Fetch-Site`」「串流計算大小」四點，並附 `tests/test_security_032.py` 的 `CsrfTest`、`MalformedAndSizeTest` 範本。
- **出處**：ADR-022 §1、SPEC-032 R1、R5、ISSUE-083、簡報附錄 C-23；延續私人 repo 2026-12-02。

### E2. Host 檢查與遠端存取

- **Host 檢查**：只接受設定中的主機名稱（127.0.0.1、localhost、Tailscale 名稱）；**空的 Host 標頭也要拒絕（400）**——原本條件寫成 `if host_header and …`，空值直接通過（ISSUE-049）。
- **遠端存取的演進**（給手機經 Tailscale 連回本機用）：
  1. 設定 `HTTP_API_TOKEN` 後，Host 不是 127.0.0.1／localhost 的請求必須帶 token（`Authorization: Bearer` 或 cookie）；**用 Host 判斷而不是來源 IP**，因為 `tailscale serve` 是從 127.0.0.1 轉發（ADR-021 §3）。
  2. `?token=` 只用來登入一次，立刻 303 轉走並換成 HttpOnly cookie，token 不留在網址與歷史紀錄。
  3. **每台裝置自己的 session**（ADR-023）：cookie 只放隨機 session id，資料庫只存它的 SHA-256；資料庫記裝置名稱與最後使用時間，可在電腦上個別撤銷（弄丟手機只撤銷那一台）；30 天沒用自動失效（SPEC-034 R5）；同一來源 10 分鐘內錯 10 次回 429。
  4. **登入頁**（SPEC-039）：手機無痕模式每次都要重輸 token，改成帳號密碼登入頁；被撤銷的裝置再連進來時回到登入頁，**不算登入失敗次數**（避免被自己鎖住）。
  5. cookie 只在 https 時加 `Secure`（SPEC-032 R19）。
- **建議母版**：`--with api` 範本的「遠端存取」選配：Host 白名單（含空值拒絕）、token 換 session、裝置表與撤銷 API／MCP 工具、登入頁、速率限制；`LOCAL_AI_ENVIRONMENT.md` 寫「不要開 0.0.0.0，要從手機用就用 Tailscale serve＋這組設定」。
- **出處**：ADR-021、ADR-023 §1、SPEC-031 R20、SPEC-033 R9、SPEC-034 R5、SPEC-039、ISSUE-049、`tests/test_remote_token.py`。

### E3. 私人檔案權限

- **真實案例（ISSUE-101）**：建立檔案時沿用預設 umask，`.env`、資料庫、登入資料夾都是其他帳號可讀。
- **做法**：網頁伺服器啟動時（以及登入後）自動收緊：`.env` 與資料庫檔 600、`DATA_DIR` 700、登入資料夾內所有資料夾 700、檔案 600（不動 symlink）。工具在 `adapters/private_dir.py`：`ensure_private_dir`、`secure_tree`、`secure_private_files`。`tests/test_private_tree.py` 檢查。
- **建議母版**：母版 `doctor` 已會 chmod；建議把同樣的收緊放到網頁伺服器與 CLI 啟動流程（不能只靠使用者跑 doctor），並附 `private_dir.py` 範本。
- **出處**：ISSUE-101、SPEC-035 R5、ADR-013 §3。

### E4. 路徑安全工具

- **真實案例**：筆記管線可用 `../` 讀寫資料夾外的檔案（ISSUE-045）；文獻 PDF 檔名只檢查第一個候選資料夾（ISSUE-047）；下載路由的課程代碼可以是 `..`（ISSUE-049）；用字串 `startswith` 判斷，`BIO101` 會誤放行 `BIO1010`（ISSUE-010）。
- **做法**（`domain/path_safety.py`）：
  - `validate_path_segment(name)`：識別碼與檔名不可含路徑分隔符號、不可 `..` 開頭、不可有萬用字元、不可是隱藏檔。
  - `ensure_within_roots(path, roots)`：解析成完整路徑後，必須在允許的根目錄之一內；用 `Path.is_relative_to`，不要用字串 `startswith`。
  - 所有讀寫檔案的地方都要經過這兩個檢查；從舊資料庫匯入的檔名也一樣（不信任舊資料）。違反時 HTTP 回 400 或 404。
  - 介面上不讓人手打路徑（A7），從源頭減少風險。
- **建議母版**：母版已有 `safe_resolve_under`；建議補上 `validate_path_segment`（給識別碼用），並在 `code-review-guard` 加提醒：`open(`、`Path(` 接上請求參數時要經過檢查。
- **出處**：ADR-013 §2、ISSUE-010、045、047、049、簡報附錄 C-24。

### E5. 帳號登入

- **規則**：程式不輸入、不保存使用者的主要帳號密碼（例：Google）；登入由使用者在瀏覽器親自完成（硬體金鑰、簡訊、風險偵測只能由人完成），程式只沿用登入狀態。第三方服務的帳密（例：圖書館 OpenAthens）只能放 `.env`，只在 config 層讀。
- **需要登入的網站用真的 Chrome**（ADR-017）：Google 登入與出版社網站會偵測「程式控制的瀏覽器」，直接回 403 或一直要求驗證（ISSUE-041、043）。做法：用獨立的使用者資料夾正常啟動 Chrome（不帶任何自動化參數，`navigator.webdriver=false`），Playwright 只用 `connect_over_cdp` 接上；登入完成、確認有登入 cookie 後，先把 `storage_state` 存到暫存檔，**用它實際讀一次資料驗證成功才取代原檔**（不覆蓋可用的登入）；檔案權限 600。不用「讀使用者主要 Chrome 的 cookie」這種範圍過大的方式。不繞過任何機器人檢查，遇到驗證由使用者自己勾選。
- **下載要授權的檔案**：在頁面內執行 `fetch(url, {credentials: 'include'})` 而不是 Playwright 的 `context.request`，後者的連線指紋與真實 Chrome 不同會被擋（ISSUE-041）。
- **登入要有入口**：整合功能時，登入服務及它的 HTTP／MCP／網頁入口與測試要一起搬（ISSUE-053）。
- **建議母版**：`api-adapter-scaffold` 加「需要使用者登入的網站」範本：`chrome_session.ensure_chrome`、CDP 連線、驗證後才取代 `storage_state`、登入狀態 API；`LOCAL_AI_ENVIRONMENT.md` 寫上面的規則。
- **出處**：ADR-001、002、013 §5、017、ISSUE-041、043、053。

### E6. 提示注入的威脅模型

- **原則**：AI 會讀到的內容（使用者上傳的 PDF、網頁、文獻）與 AI 的產出（報告、家教回覆、筆記標籤、檔名）一律當成陌生人寫的資料。具體防線：
  1. 顯示時跳脫（D4）、嚴格 CSP（D1、D2）、AI 產生的 HTML 放沙箱（D4）。
  2. 會改資料或花額度的 MCP 工具一律要 `confirm=True`，未確認只回報影響範圍（C14）；原因是 AI 可能被網頁或文件裡的文字誘導去刪資料。
  3. 路徑與識別碼經過路徑安全檢查（E4）。
  4. 最小權限：把 AI 也當成需要限制權限的使用者（簡報附錄 C-26）。
- **建議母版**：`LOCAL_AI_ENVIRONMENT.md` 或新的 `docs/standards/security/prompt_injection.md` 寫這個威脅模型，並列出「哪些地方會顯示 AI 產出」的盤點方法（本專案前端有 59 處）。
- **出處**：ADR-013、ISSUE-046、048、簡報 p.24、附錄 C-18、C-26。

### E7. 供應鏈

- **做法**：
  - CI 每次跑 `uv run pip-audit --skip-editable` 與 `pnpm audit --audit-level=high`。第一次掃描就發現 pypdf 有 10 個已知漏洞（pypdf 用來讀使用者的 PDF，屬於不可信輸入，ISSUE-082）。
  - GitHub Actions 一律用 commit SHA 鎖版本（後面註解版本號），由 Dependabot 更新；workflow 預設 `permissions: contents: read`，只有 Pages 另外給 `pages: write`、`id-token: write`（SPEC-034 R3）。
  - `dependabot.yml` 忽略所有 semver-major（大版本另外手動評估）與被其他套件鎖住的範圍（例：notebooklm-py 限制 `httpx<0.29`，Dependabot 每週嘗試升級都失敗，ISSUE-089）；CI 的 `push` 只在 main、PR 用 `pull_request`，同一個 commit 不跑兩次。
  - 授權檢查：避免 AGPL 套件（例：PyMuPDF），否則整個程式通常也要公開原始碼（簡報 p.25）。建議用 `pip-licenses` 在 CI 擋。
  - 偶爾跑 `bandit`（ISSUE-100 用它確認只剩已知安全的 `urlopen`），可列入 A4 的可選資安掃描。
  - 主要依賴有大版本上限（例：`pypdf<7`）避免意外大改。
- **建議母版**：CI 範本（F2）內建前兩點；附 `dependabot.yml` 範本（忽略 major）；`ENVIRONMENT_AND_DEPENDENCIES.md` 加授權規則與檢查指令。
- **出處**：ISSUE-082、089、SPEC-031 R8、SPEC-033 R2–R3、SPEC-034 R3、SPEC-037 R3、簡報 p.25；延續私人 repo 2026-12-02。

### E8. OWASP Top 10:2025 規範檔與對照表

- **現況（回答「有沒有獨立檔案」）**：**沒有**。本專案與母版都沒有獨立的 OWASP 規範檔；之前只有簡報附錄 C-21 的一頁對照表，只寫了「本專案對應做了什麼」，沒寫每一類的規則是什麼、要檢查什麼。下面的內容寫成可以直接放進母版 `docs/standards/security/owasp_top10.md` 的樣子。
- **OWASP Top 10 是什麼**：OWASP（Open Worldwide Application Security Project）是非營利的網頁資安組織，Top 10 是它整理的「十大網頁風險**類別**」，每類底下有很多具體弱點（CWE 編號）。它不是十條規則，而是十個要逐一檢查的方向。2025 版的十類如下。
- **用法**：多角色計畫（A2）的資安角色逐類寫要求；每個專案在 `docs/architecture/ARCHITECTURE.md` 附「本專案對照」（每類寫做法、ISSUE 編號、還沒做的缺口）；`compliance-scanner` 檢查有沒有填。

#### A01 存取控制失效（Broken Access Control）

- **意思**：使用者（或 AI、或其他網站）能做超出自己權限的事：看到別人的資料、改不該改的東西、讀到資料夾外的檔案。2025 版把 SSRF（讓伺服器替攻擊者去連內部網址）也併進這一類。
- **常見例子**：路徑穿越（`../`）；用網址上的 id 直接存取別人的資料；跨站請求偽造（CSRF）；沒有登入也能呼叫的 API；伺服器去抓使用者給的任意網址。
- **必做規則**：
  1. 預設拒絕：沒明確允許的就不給（伺服器只綁 127.0.0.1；遠端一律要登入，見 E14）。
  2. 每個讀寫檔案的地方經過路徑檢查（E4）；識別碼不准含路徑符號。
  3. 會改資料的 HTTP 方法擋跨站（E1）；會改資料的 MCP 工具要 `confirm`（C14）。
  4. 伺服器要替使用者抓外部網址時，限制網域白名單並檢查跳轉後的主機（本專案下載學習網頁只准 `*.google.com`，ISSUE-070）。
  5. 多使用者時，每個查詢都帶「目前使用者」條件，不能只靠前端隱藏按鈕。
- **怎麼驗證**：路徑穿越測試（`../`、`..` 當 id、前綴相同的資料夾）；CSRF 測試（`Origin: https://evil.example`、`null`）；未登入呼叫每個 API 應得 401（可從 OpenAPI 自動列出）。
- **範本內建**：Host 白名單、`safe_resolve_under`、CSRF pack（母版已有）；E1、E4、E14 建議補上的部分。
- **本專案**：只聽 127.0.0.1；遠端要登入、可逐台撤銷；路徑檢查；MCP 要確認（ISSUE-010、045、047、049、083）。

#### A02 安全設定錯誤（Security Misconfiguration）

- **意思**：程式本身沒錯，但設定讓它不安全：預設帳密、開了不該開的功能、缺安全標頭、錯誤頁洩漏內部資訊、權限過寬。
- **常見例子**：伺服器綁 `0.0.0.0`；除錯模式開著；沒有 CSP；錯誤訊息帶出堆疊與路徑；`.env` 與資料庫所有人可讀；空的 Host 標頭被放行。
- **必做規則**：
  1. 安全的預設值：只綁 127.0.0.1（核心規則 9）、除錯關閉、嚴格 CSP（D1、D2）、`X-Content-Type-Options: nosniff`、`Referrer-Policy: no-referrer`、`frame-ancestors 'self'`。
  2. 500 錯誤不回傳內部訊息（C3）。
  3. 私人檔案 600／700（E3）。
  4. 每個環境的設定只來自 `.env` 並有範例檔（`.env.example` 不放真值）。
- **怎麼驗證**：測試檢查回應標頭；e2e 監聽 CSP 違規；空 Host、未知 Host 回 400；權限測試（`test_private_tree.py`）。
- **本專案**：CSP 等安全標頭、Host 檢查（ISSUE-049）、權限收緊（ISSUE-101）。

#### A03 軟體供應鏈失效（Software Supply Chain Failures）

- **意思**：用到有漏洞、被竄改或來路不明的套件、工具、CI 動作。2025 版從「使用有漏洞的元件」擴大成整條供應鏈。
- **常見例子**：套件有已知 CVE；CI 用 `@v4` 這種可變標籤，被換掉內容；CI token 權限過大；安裝時不鎖版本。
- **必做規則**：
  1. 依賴一律鎖定（`uv.lock`、`pnpm-lock.yaml`），CI 用 `--locked`／`--frozen-lockfile`。
  2. CI 每次掃漏洞（`pip-audit`、`pnpm audit`），有漏洞就紅燈。
  3. GitHub Actions 用 commit SHA 鎖版；workflow 預設 `permissions: contents: read`。
  4. Dependabot 只自動提出小版本，大版本手動評估；授權檢查（避免 AGPL）。
  5. 只從官方來源安裝；不 `curl | sh` 不明腳本。
- **怎麼驗證**：CI 的漏洞掃描步驟；測試檢查 workflow 內每個 `uses:` 都是 40 字元 SHA。
- **本專案**：見 E7（ISSUE-082、089）。

#### A04 加密失效（Cryptographic Failures）

- **意思**：敏感資料沒有加密、加密方式太弱，或金鑰管理不當。
- **常見例子**：密碼明文存放或用 MD5／SHA-1；用 http 傳登入資料；token 用可預測的亂數；備份檔沒加密就放雲端。
- **必做規則**：
  1. 傳輸：本機以外一律 HTTPS（本專案靠 Tailscale serve）；cookie 在 https 時加 `Secure`，並一律 `HttpOnly`、`SameSite=Lax`。
  2. 密碼：不存明文；要存就用慢雜湊（`hashlib.scrypt`、argon2、bcrypt）加鹽；比對用常數時間（`hmac.compare_digest`）。
  3. token 與 session id 用 `secrets.token_urlsafe(32)` 產生；資料庫只存它的 SHA-256。
  4. 不保存第三方主要帳號的密碼（E5）。
  5. 離開這台電腦的備份要加密（G6）。
- **怎麼驗證**：程式掃描禁止 `random` 產生 token、禁止 `md5`／`sha1` 用在密碼；測試確認資料庫裡找不到 token 原文。
- **本專案**：Tailscale HTTPS；session 只存 SHA-256；加密備份。**缺口**：登入模式的密碼目前放在 `.env` 明文比對（SPEC-039 R4），多人登入時要改成雜湊（E14）。

#### A05 注入攻擊（Injection）

- **意思**：外部輸入被當成程式或指令執行：SQL、作業系統指令、HTML／JavaScript（XSS），以及 AI 時代的提示注入。
- **常見例子**：用字串組 SQL；`subprocess(shell=True)` 接使用者輸入；把 AI 產出直接塞進 `innerHTML`；Markdown 的 `javascript:` 連結（ISSUE-046）。
- **必做規則**：
  1. 資料庫一律參數化查詢或 ORM；識別字（資料表名）不得來自輸入，必要時用 `""` 跳脫（ISSUE-100）。
  2. 不用 `shell=True`；指令參數用清單傳。
  3. 顯示外部或 AI 內容一律經跳脫工具（D4）；Markdown 連結白名單。
  4. 嚴格 CSP 當第二道防線（D1、D2）。
  5. 提示注入當成威脅模型處理（E6）。
- **怎麼驗證**：XSS 測試字串（含 `"`、`'`、`javascript:`）；`bandit` 掃 `shell=True` 與字串 SQL；e2e CSP 違規 0。
- **本專案**：ISSUE-046、080、100；ADR-013、019、021。

#### A06 不安全的設計（Insecure Design）

- **意思**：問題不在程式寫錯，而是設計時就沒考慮威脅（例：沒想到別的網站能對 127.0.0.1 送請求）。
- **必做規則**：
  1. 規格寫「不做什麼」與威脅（B2）；動工前多角色計畫，資安角色以本表逐類提要求（A2）。
  2. 會改資料的流程先預覽、要確認、只封存不刪除（B4）。
  3. 設定上限：請求大小、次數、檔案數、解壓縮總量（E1、C12）。
  4. 重要決策寫 ADR，記下考慮過的攻擊方式。
- **怎麼驗證**：每份規格的資安角色要求都有對應驗收情境與測試（B1）。
- **本專案**：8 輪多角色審核（SPEC-030～037）；但都是事後做，A2 建議改到動工前。

#### A07 身分驗證失效（Authentication Failures）

- **意思**：登入機制可被猜、被繞過，或 session 管理不當。
- **常見例子**：沒有猜測次數限制；token 放在網址被記進歷史與 log；session 永不過期；登出後 cookie 仍有效；撤銷後的裝置把使用者鎖住。
- **必做規則**：
  1. 失敗次數限制：同一來源 10 分鐘 10 次後回 429（被撤銷的舊 cookie 不算失敗，SPEC-039 R1）。
  2. 憑證不放網址；`?token=` 只用來登入一次並立即轉走換成 HttpOnly cookie。
  3. 每台裝置自己的 session，可撤銷，閒置 30 天失效。
  4. log 遮蔽 token（C16）。
  5. 三種存取模式的規則見 E14。
- **怎麼驗證**：`test_remote_token.py` 類的測試（錯 10 次 429、撤銷後回登入頁、cookie 不含 token）。
- **本專案**：ADR-021、023、SPEC-039、ISSUE-085。

#### A08 軟體或資料完整性失效（Software or Data Integrity Failures）

- **意思**：資料或更新在沒被驗證的情況下被接受或寫壞：不完整的寫入、被竄改的匯入檔、重複執行造成重複扣款。
- **必做規則**：
  1. 原子寫入＋跨程序鎖（C11）。
  2. 匯入檔驗 manifest 與 SHA-256，先驗證再寫入（C12）。
  3. 會花錢或額度的請求用冪等鍵（C8）。
  4. 更新前備份、還原用 backup API（C10、G1）。
  5. 只從自己的發布標籤更新（G1）。
- **怎麼驗證**：兩個程序同時寫的測試；竄改過的匯入檔被拒絕；同一冪等鍵重送不重做。
- **本專案**：ISSUE-075、095、100；ADR-026。

#### A09 日誌與警示失效（Security Logging and Alerting Failures）

- **意思**：出事了卻沒有紀錄，或有紀錄但沒人知道。2025 版特別強調「警示」。
- **必做規則**：
  1. 每個模組有 logger，例外一律記 log（C16）；用 run id 串起一次執行。
  2. 記安全事件：登入失敗、429、CSRF 擋下、路徑檢查失敗、裝置撤銷。
  3. 不記秘密與個資（token 遮蔽）。
  4. 重要失敗要「推」給人：系統通知、網頁橫幅、CI 紅燈自動提示（F3），不能只寫進 log。
  5. 欄位、事件名稱（OWASP Logging Vocabulary）、不能記的內容、防 injection、保存與防竄改、查詢工具，詳見 C17 的「log 規格」。
- **怎麼驗證**：測試確認上述事件有 log 且不含 token；CI 結果在推送後自動檢查。
- **本專案**：logger 與 run id 齊全；**缺口**：CI 紅燈曾兩次沒人看（簡報附錄 B-7），安全事件沒有集中的檢視頁。

#### A10 例外狀況處理不當（Mishandling of Exceptional Conditions）

- **意思**：錯誤沒處理好，造成當機、洩漏資訊，或「失敗時反而放行」（fail open）。2025 版新增的類別。
- **常見例子**：驗證程式出錯時直接放行；`except: pass` 吞掉錯誤；外部服務回 failed 狀態卻當成功（ISSUE-005）；錯誤處理器本身出錯變 500（ISSUE-084）。
- **必做規則**：
  1. 失敗時拒絕（fail closed）：驗證、權限、路徑檢查出錯一律當成不通過。
  2. 錯誤類型決定狀態碼，不看訊息文字（C3）；500 不洩漏內部訊息。
  3. 禁止 `except: pass`，籠統的 `except Exception` 數量只減不增（C4）。
  4. 外部服務的回傳狀態也要檢查失敗（C7）。
- **怎麼驗證**：送壞掉的 JSON、超大請求、外部服務回 failed 的測試；技術債上限測試。
- **本專案**：ADR-022、ISSUE-005、084、093。

### E9. Twelve-Factor 規範檔與對照表

- **現況**：**沒有**獨立檔案；之前只有簡報附錄 C-20 的對照表。下面的內容寫成可以直接放進母版 `docs/standards/architecture/twelve_factor.md` 的樣子。
- **Twelve-Factor 是什麼**：Heroku 在 2011 年整理的「寫網路服務的十二條原則」（12factor.net），原本針對放在雲端、很多人用的服務。本機個人工具不一定每條都適用，但逐條判斷能確保最重要的幾條（設定放環境變數、依賴明確、日誌與管理工作）不漏。
- **用法**：每個專案在 `ARCHITECTURE.md` 附對照表，每條寫「照做／調整／不適用」與理由；範本預設已照做的不用再寫理由。

#### I. 程式碼庫（Codebase）
- **原文規則**：一份程式碼，用版本控制追蹤，可以部署很多次。一個 app 對應一個 repo；共用的程式抽成套件，不要複製。
- **檢查清單**：只有一個 git repo；不同環境（開發、正式）用同一份程式、不同設定；不在 repo 外放「另一份改過的版本」。
- **範本預設**：照做（git＋agentctl）。**本專案**：照做；私人 repo 只是舊歷史（ADR-027）。

#### II. 依賴（Dependencies）
- **原文規則**：明確宣告並隔離所有依賴，不依賴系統上剛好裝了的套件或工具。
- **檢查清單**：所有套件寫在 `pyproject.toml`／`package.json` 並有 lock 檔；只用 `uv`／`pnpm` 裝在專案內（核心規則 8）；外部工具（Chrome、Node）的版本與路徑寫進設定並在 `doctor` 檢查。
- **範本預設**：照做。**本專案**：照做（uv.lock、pnpm-lock，禁止全域安裝）。

#### III. 設定（Config）
- **原文規則**：會隨環境改變的設定（資料庫網址、金鑰、外部服務位址）放在環境變數，不寫在程式裡。判斷方法：這個 repo 現在公開，會不會洩漏任何憑證？
- **檢查清單**：設定都在 `.env`，只有 config 層讀（核心規則 5、C1）；`.env.example` 列出所有鍵但不放真值；程式裡沒有寫死的路徑、網址、金鑰。
- **範本預設**：照做。**本專案**：照做，這是最重要的一條。

#### IV. 外部服務（Backing Services）
- **原文規則**：資料庫、佇列、外部 API 都當成「附加的資源」，用網址或設定接上，換掉不用改程式。
- **檢查清單**：資料庫網址、Ollama 位址等都在設定裡；外部服務都經 adapter（C7），可以換成假的（F9）。
- **範本預設**：照做。**本專案**：照做（資料庫網址空白用 SQLite、可換 PostgreSQL）。

#### V. 建置、發布、執行（Build, Release, Run）
- **原文規則**：三個階段嚴格分開：建置（產生可執行的東西）→ 發布（建置結果＋設定，給一個版本號）→ 執行。執行中不能改程式。
- **檢查清單**：每個發布有版本標籤與 CHANGELOG；更新只到發布標籤（G1）；有產生檔的話在建置階段產生並檢查過期。
- **範本預設**：調整。**本專案**：調整——沒有建置步驟（前端不打包，Python 直接執行），發布用版本標籤，`update.sh` 更新到標籤。

#### VI. 程序（Processes）
- **原文規則**：程式以一個或多個「無狀態」程序執行，彼此不共用記憶體；需要保存的狀態放在外部服務（資料庫）。
- **檢查清單**：狀態不只放在記憶體（C6 的教訓：記憶體集合和資料庫不同步讓佇列卡死）；多個程序（網頁、MCP、watch）同時寫同一檔案要加鎖（C11）；重開程式不會遺失工作。
- **範本預設**：調整。**本專案**：調整——狀態在資料庫與 DATA_DIR，部分 JSON 檔要加檔案鎖。

#### VII. 綁定埠（Port Binding）
- **原文規則**：程式自己開一個埠提供服務，不依賴外部的網頁伺服器容器。
- **檢查清單**：`uvicorn` 由程式自己啟動；埠號在設定裡並登記在 `PORTS.md`（G3）；只綁 127.0.0.1。
- **範本預設**：照做。**本專案**：照做（127.0.0.1:8768）。

#### VIII. 並行（Concurrency）
- **原文規則**：要處理更多工作時，靠增加程序（水平擴充）而不是把單一程序做大。
- **檢查清單**：工作類型分開（網頁程序、背景工作）；背景工作用佇列（C6）；單機工具可註明不適用。
- **範本預設**：視專案。**本專案**：不適用——一個人用，只有網頁與 MCP 兩個程序。

#### IX. 可隨時丟棄（Disposability）
- **原文規則**：程序可以快速啟動、被停止時優雅結束；突然當掉也不會留下壞掉的狀態。
- **檢查清單**：啟動時救回卡住的工作（C6）；結束時完成或放回進行中的工作；寫檔用原子寫入（C11）；Playwright 等外部程序有逾時保護（E13）。
- **範本預設**：照做。**本專案**：調整——啟動時救回卡住的工作（ISSUE-038、054、057）。

#### X. 開發與正式一致（Dev/Prod Parity）
- **原文規則**：開發、測試、正式環境盡量相同：同樣的程式版本、同樣的外部服務種類、同一批人。
- **檢查清單**：測試用和正式同一種資料庫（SQLite）；隔離伺服器（F6）用真實程式＋假資料；CI 是乾淨環境，用來抓「只在開發機成立」的假設（ISSUE-094、102）。
- **範本預設**：照做。**本專案**：調整——同一台 Mac；示範版是靜態頁。

#### XI. 日誌（Logs）
- **原文規則**：把日誌當成事件流輸出到標準輸出，由執行環境收集，程式不自己管檔案。
- **檢查清單**：每個模組用 logger（核心規則 12）；用 run id 串起一次執行；不記秘密；有固定位置與保留期限。
- **範本預設**：調整。**本專案**：調整——本機工具沒有收集日誌的平台，所以寫到 `DATA_DIR/logs/`，用 run id 串接。

#### XII. 管理工作（Admin Processes）
- **原文規則**：資料庫遷移、修資料、一次性的維護工作，用和正式程式同一份程式碼與設定，以一次性指令執行。
- **檢查清單**：維護工作都是指令（`agentctl`、`db-restore`、`init-data`、`db_migration_check.py`），不是手動改資料庫；指令先預覽（B4）。
- **範本預設**：照做。**本專案**：照做。

- **本專案小結**：6 條照做（I、II、III、IV、VII、XII）、5 條調整（V、VI、IX、X、XI）、1 條不適用（VIII）。

### E10. `SECURITY.md` 範本

- **本專案的內容**：支援的版本（只有最新版收安全修補）、回報方式（不要開公開 issue，用 GitHub 的 private vulnerability reporting，7 天內回覆）、範圍（本機執行、只綁 127.0.0.1；跨站改資料、路徑穿越、遠端 token 外洩、逃出 CSP 屬於相關回報），中英對照。
- **建議母版**：公開專案附 `SECURITY.md` 範本；`publish` 流程檢查存在；GitHub 的 private vulnerability reporting 與 Dependabot alerts 預設開啟。
- **出處**：SPEC-036 R13、`SECURITY.md`。

### E11. 「開工第一天」資安清單

- **為什麼**：本專案的資安防線幾乎都是後來補的，下次一開始就先做（簡報 p.25）。
- **清單**（`new_project` 完成後列出並逐項確認）：
  1. 秘密只放 `.env`，存檔前自動掃描；範例檔不放真資料（ISSUE-096 範例檔曾有真的信箱）。
  2. 檔案權限只有自己能讀：`.env`、資料庫、登入資料夾（E3）。
  3. 伺服器只聽本機，並檢查連線的主機名稱（E2）。
  4. 遠端要登入；token 不放網址、不寫進 log（E2、C16）。
  5. AI 產出當成不可信內容（E6）。
  6. 路徑鎖在資料夾內；匯入的壓縮檔先檢查再解開（E4、C12）。
  7. 會改資料的動作要確認，並擋冒用身分的請求（C14、E1）。
  8. 測試不准碰真帳號、真網路（F1）。
  9. 定期掃套件漏洞與授權（E7）。
  10. 公開前檢查個資；私人開發與公開發布分開（E12）。
  11. **給使用者的一條**：帳號密碼不要直接貼進 AI 對話（對話紀錄會被存檔）；寫進 `.env` 再告訴 AI 去讀。
- **建議母版**：放進 `docs/standards/security/day_one.md`，`new_project` 結束時印出；能自動化的（1、2、3、8、9）由範本直接做好。
- **出處**：簡報 p.25。

### E12. 公開 repo 衛生

- **真實案例**：repo 一開始就公開，範例設定直接複製自個人設定，測試與紀錄用真實課程當範例，含使用者信箱與名字縮寫（ISSUE-096）；公開版的預設資料夾名稱和私人版一樣，clone 在同一層會讀寫舊資料（ISSUE-098）；發布流程把 `dependabot.yml` 帶到公開 repo，它開的 PR 會被下次發布覆蓋（ISSUE-101）。
- **本專案的演進**：ADR-025 先改成「私人 repo 開發＋每個版本去識別化後發布到公開 repo」（`publish_public.py`：git archive 標籤 → 排除任務卡、交接、Agent 入口、規劃文件 → 替換清單 → 禁用字樣掃描 → 在副本跑完整測試 → 才推送並建 Release）；ADR-027 再改成「直接在公開 repo 開發」，條件是範例、測試、文件一律去識別化，Agent 入口檔（`CLAUDE.md`、`GEMINI.md`、`.cursor/`、`.windsurf/`、`.github/copilot-instructions.md`）與個人工作紀錄放進 `.gitignore`。
- **規則**：範例用 `example.com` 與中性名稱，網頁不寫死人名或縮寫（SPEC-035 R2）；真實資料只放 `DATA_DIR` 或私人的任務 checklist；公開 repo 附 MIT LICENSE（SPEC-035 R9）；公開版預設資料夾與登入資料夾用公開專案名稱（A11）；別人的圖只用開放授權並標註（A8）。`tests/test_public_repo_hygiene.py` 掃描範例與頁面中的個資字樣。
- **GitHub 端的安全設定**（公開 repo 預設開啟，最好用指令設定，呼應 A1）：Dependabot 警示（alerts）、Dependabot 自動安全修補（security updates）、私下回報漏洞（private vulnerability reporting，配合 E10 的 `SECURITY.md`）、main 分支保護（禁止強制推送與刪除）。可用 `gh api` 一次設定，例如 `gh api -X PUT repos/<owner>/<repo>/vulnerability-alerts`、`gh api -X PUT repos/<owner>/<repo>/automated-security-fixes`、`gh api -X PUT repos/<owner>/<repo>/private-vulnerability-reporting`，分支保護用 `gh api -X PUT repos/<owner>/<repo>/branches/main/protection`。
- **建議母版**：`new_project` 問「這個 repo 會公開嗎？」，會公開就預設上面的 `.gitignore`、`test_public_repo_hygiene.py`（禁用字樣清單放 `.env` 或私人設定）、LICENSE、`SECURITY.md`；需要私人開發＋公開發布的專案再提供 `publish_public.py` 範本。
- **出處**：ISSUE-096、098、101、ADR-025、027、SPEC-035 R1–R2、R7、R9；延續私人 repo 2026-12-02。


### E13. 瀏覽器自動化的登入與被擋：完整解法手冊

- **背景**：本專案與前身 note-studio 用 Playwright 操作 Gemini Notebook、Gemini 網頁版與出版社網站，遇過幾乎所有登入與被擋的狀況。下面依「現象 → 原因 → 做法」整理，可直接當母版 `docs/standards/coding/browser_automation.md`。

#### 1. Google 拒絕登入（「這個瀏覽器或應用程式可能不安全」「Couldn't sign you in」）
- **原因**：Playwright 啟動的瀏覽器帶自動化特徵：`--enable-automation`、`navigator.webdriver = true`、假的 user agent，而且登入當下 Playwright 已經接在頁面上（note-studio ISSUE-039、本專案 ADR-017、SPEC-022）。
- **做法**：
  1. **用一般方式啟動真的 Google Chrome**：獨立的使用者資料夾（每個用途一個，例：`DATA_DIR/state/notebooklm_chrome_profile`、`DATA_DIR/state/gemini_profile/chrome_user_data/`）、**固定的**本機除錯埠、不帶任何自動化參數（`adapters/gemini/chrome_session.py:ensure_chrome`）。
  2. **登入期間不接上頁面**：只透過除錯埠的 HTTP 介面讀分頁網址（`list_tab_urls`），使用者自己在 Chrome 裡登入。
  3. 分頁回到目標網站、而且有有效的 Google 登入 cookie 時，才用 `connect_over_cdp` **短暫接上**、存下 `storage_state.json`（權限 600）、馬上斷開。
  4. 細節：`--remote-debugging-port=0`（隨機埠）會讓 `navigator.webdriver` 變成 true，固定埠才是 false；固定埠時 Chrome 不會寫 `DevToolsActivePort` 檔，所以埠號要由設定提供。
  5. **不要**連使用者平常用的 Chrome 主設定檔（Chrome 136 起不允許對預設資料夾開遠端除錯埠，風險也過大）；**不要**用「讀主要 Chrome 所有 cookie」的方式（notebooklm-py 的 `--browser-cookies`，範圍過大）。

#### 2. 一直要求重新登入
- **原因與做法**：
  1. **把 cookie 搬到另一個瀏覽器容易被 Google 判定失效**：Gemini 網頁版生成時不再用 `storage_state` 開新瀏覽器，而是用 CDP 接上**同一個已登入的 Chrome 設定檔**，登入狀態留在設定檔裡（note-studio ISSUE-039）。
  2. **一次檢查失敗就刪掉憑證**（note-studio ISSUE-030）：即時檢查（live check）因為網路暫時失敗，程式直接呼叫登出把憑證檔刪了，使用者被迫重登。規則：**檢查失敗只標「未通過」，永遠不刪檔；只有使用者明確按登出才刪**。
  3. **新登入覆蓋了可用的舊登入**：新存的憑證先寫到暫存檔，用它**實際讀一次資料驗證成功才取代原檔**；逾時或驗證失敗，原檔不變（SPEC-022 S2、S3）。
  4. **兩個用途共用一個 Chrome 設定檔互相干擾**：Gemini 筆記可能以無視窗模式佔用 Chrome，登入視窗就看不到；所以每個用途各自一個設定檔（ADR-017）。同一個設定檔同時只能有一個 Chrome：`ensure_chrome` 發現已在執行就沿用，並有啟動鎖（鎖有逾時，避免死鎖）。
  5. **憑證保留天數可設定**：預設 30 天，0 表示跟隨 Google 的到期日，網頁可改（SPEC-019）。
  6. **登入狀態要看得到**：設定頁的「登入狀態」卡片對每個需要登入的服務顯示 ready／expired／missing，旁邊有「登入」按鈕；CLI、HTTP、MCP（要 `confirm`）三個入口都能登入（`services/auth_status.py`、SPEC-022 R3）。外部服務未登入時 API 回 200 `{"signed_in": false}`，不是錯誤（ISSUE-097）。
  7. **不在已接上的視窗裡登入**：生成時發現未登入，直接報錯請使用者先按「登入」，不要在 Playwright 已接上的視窗裡登入（會被拒絕）。

#### 3. 登入誤判（視窗一開就說登入成功並關掉）
- **原因**：用畫面元素判斷登入（例：頁面有輸入框），但未登入的首頁也有輸入框預覽（note-studio ISSUE-025）。
- **做法**：檢查瀏覽器裡的 Google 核心登入 cookie（`SID`、`SSID`、`__Secure-1PSID` 等）存在且未過期，並確認網址在目標網站、不在 `accounts.google.com`；再加上頁面沒有「登入」連結。

#### 4. 機器人檢查（Cloudflare）一直循環
- **原因**：Cloudflare 偵測到受自動化控制的瀏覽器；驗證頁會短暫消失再重導向，只檢查一次就以為通過（ISSUE-043）。
- **做法**：
  1. 改用第 1 點的真 Chrome＋CDP，`navigator.webdriver=false`；使用者勾選一次通常就通過（2026-11-26 實測）。
  2. 等待時要**連續兩次**檢查都不是驗證頁才算通過；讀頁面標題失敗視為仍在跳轉。
  3. **絕不自動點驗證、不改瀏覽器指紋、不繞過**（ADR-011）：遇到驗證就等使用者處理；無人值守模式（`wait_seconds=0`）直接拋 `NeedsUserError`，該項標成待處理，不卡住整批。
  4. 備案：讓使用者用自己的瀏覽器手動下載，放進指定資料夾（`scratch/literature/`），系統自動掃描補入。

#### 5. 下載需要授權的檔案被擋（403）
- **原因**：Playwright 的 `context.request` 是在瀏覽器外送出的請求，連線指紋和真 Chrome 不同（ISSUE-041）。
- **做法**：在頁面內執行 `fetch(url, {credentials: 'include'})`，以 base64 傳回；網址改用直接下載的變體（例：Wiley `/doi/pdfdirect/...?download=true`）。

#### 6. 額度用完、被限流
- **做法**：
  1. 多語言偵測限流橫幅（英文 `Limit reached · Resets 1:43 PM`、中文「已達上限」「配額」），不只靠 `role="alert"`（note-studio ISSUE-043）。
  2. Playwright 嚴格模式下多個元素符合會拋錯：用 `locator.count() > 0 and locator.first.is_visible()`。
  3. **解析恢復時間**並存起來，到點前一律不送出；解析時間要用**本機時區**再轉 UTC 存（曾把「下午 2:15」存成 14:15 UTC，晚了 8 小時，note-studio ISSUE-065）；解析不到才保底 1 小時（原本寫死 60 秒，造成頻繁重試）。
  4. 有官方用量 API 的（notebooklm-py `get_usage()`）就讀回報的 `resets_at`，動工前先查額度（ISSUE-005、008）。
  5. **不用多個帳號繞過限制**（PROJECT_RULES）。

#### 7. 模型被靜默降級
- **原因**：Gemini 網頁版會把模型從高階靜默換成低階（例：4 Argon → 3.5 Flash-Lite），產出品質下降但沒有錯誤（note-studio ISSUE-066）。
- **做法**：送出前核對模型選單；收到回覆後從「更多選項 → 回應詳情」讀出實際使用的模型（`[data-test-id="model-line"]`），不符就重試或標記待檢查。選擇器要用真實頁面的屬性（`aria-label` 大小寫、圖示名稱），並有測試鎖住。

#### 8. Playwright 卡死
- **原因**：`sync_playwright()` 啟動時和 node 驅動程式的握手可能永久卡住；等待使用者關視窗也可能無限等待（note-studio ISSUE-050）。
- **做法**：啟動加 60 秒看門狗，逾時就結束驅動子程序並重試；等待視窗關閉要有逾時與斷線偵測；無視窗模式改送一般 Chrome 的 user agent（無視窗的 UA 會暴露）。

#### 9. 其他規則
- 程式不輸入、不保存主要帳號密碼（E5）；登出會刪除該用途的 Chrome 設定檔。
- 登入資料夾 700、憑證檔 600（E3）。
- 測試用假的 CDP 端點與假瀏覽器物件（`tests/test_notebook_chrome_login.py` 13 項、`tests/test_literature_chrome_cdp.py`），不連真的 Google（F1）。
- 網頁選擇器集中在一個檔（`selectors.py`），改版時只改一處；從 DOM 讀回的內容要有備援並記 log。

- **建議母版**：把 `chrome_session.py`（`ensure_chrome`、`list_tab_urls`、`cdp_endpoint`、啟動鎖）、登入服務骨架（暫存檔＋驗證後取代、檢查失敗不刪檔、狀態 ready／expired／missing）、限流偵測與恢復時間解析、Playwright 看門狗做成 `api-adapter-scaffold` 的「需要登入的網站」選項，並附上面的規範文件與假 CDP 測試範本。
- **出處**：ADR-011、017、SPEC-019、SPEC-022、ISSUE-005、008、041、043、053、097；note-studio ISSUE-025、030、039、043、050、065、066。

### E14. 系統存取的三種模式：直接開啟／預設 token／登入

- **使用者要求（2026-12-14）**：系統要分成三種進入方式：直接打開就可以使用；用預設 token 進入系統；用登入的方法（後期可以考慮整個 Google 帳號登入）。
- **本專案目前的做法（其實已經是混合模式）**：本機（Host 是 127.0.0.1／localhost）不需要任何驗證＝模式一；設定 `HTTP_API_TOKEN` 後，從 Tailscale 等遠端主機名稱連進來要 token，換成每台裝置的 session＝模式二（ADR-021、023）；`.env` 同時設 `HTTP_LOGIN_USERNAME`、`HTTP_LOGIN_PASSWORD` 時登入頁改成帳號密碼欄位＝模式三的單人版（SPEC-039 R4）。缺點是這三種是靠「有沒有設定某些鍵」隱含決定，不是明確的模式，新專案也沒有範本。
- **建議**：母版用一個設定 `ACCESS_MODE`（值：`open`、`token`、`login`；之後加 `google`）明確切換，三個入口（網頁、HTTP、MCP）都依它判斷。

#### 模式一：直接開啟（`ACCESS_MODE=open`）
- **適用**：只有自己、只在這台電腦用的工具（本機 App、開發中）。
- **行為**：不需要任何登入，打開就能用。
- **必備防線（不能因為沒有登入就省略）**：
  1. 伺服器**只准綁 127.0.0.1**；設定成其他位址時拒絕啟動並說明「要給其他裝置用，請改用 token 或 login 模式」。
  2. Host 白名單只有 127.0.0.1／localhost（防 DNS rebinding）。
  3. CSRF 檢查照開（E1）：任何網頁都能對 127.0.0.1 送請求，「本機」不等於「安全」（ISSUE-083）。
  4. MCP 的 `confirm` 照開（E6）。

#### 模式二：預設 token（`ACCESS_MODE=token`）
- **適用**：自己的手機、平板經 Tailscale 連回來；或分享給少數信任的人，不需要分帳號。
- **行為**：第一次進入時輸入 token（登入頁 `POST` 表單，不放網址），之後每台裝置有自己的 session。
- **關於「預設」**：token **不能是寫死在範本裡、每個安裝都一樣的預設值**（等於沒有密碼）。做法是 `install.sh` 第一次安裝時用 `secrets.token_urlsafe(32)` 自動產生並寫進 `.env`，在終端機顯示一次（可另外顯示 QR code 給手機掃），之後 `agentctl token show／rotate` 查看或更換。對使用者來說是「安裝好就有一組預設 token」，但每個安裝都不同。
- **必備規則**：token 不放網址、不進 log（C16）；每台裝置自己的 session，資料庫只存 SHA-256，可個別撤銷、閒置 30 天失效；同一來源 10 分鐘錯 10 次回 429，被撤銷的舊 cookie 不算失敗（E2、SPEC-039）；換 token 時所有裝置 session 失效；本機（127.0.0.1）是否也要 token 可設定（預設不用）。
- **API／MCP 用戶端**：Open WebUI 等伺服器端程式用 `Authorization: Bearer <token>`；本機 stdio 的 MCP 不經 HTTP，不需要 token。

#### 模式三：登入（`ACCESS_MODE=login`）
- **適用**：多人使用、每個人要有自己的資料或權限，或要記錄「誰做了什麼」。
- **行為**：帳號＋密碼登入；資料表 `users`（帳號、密碼雜湊、角色、建立時間、停用旗標）；角色至少分 `admin`（管理帳號、裝置、設定）與 `user`。
- **必備規則**：
  1. 密碼用慢雜湊加鹽（`hashlib.scrypt` 或 argon2），比對用常數時間；**不再把密碼放 `.env` 明文**（目前 SPEC-039 R4 的單人版做法只適合模式二的延伸）。
  2. 第一個管理員帳號由 CLI 建立（`agentctl user add --admin`），不提供預設帳密。
  3. 登入頁欄位加 `autocomplete="username"`、`"current-password"`，讓 iPhone 鑰匙圈與密碼管理員能自動填寫。
  4. session 規則同模式二（每台裝置、可撤銷、閒置失效、失敗次數限制）；登出要讓 session 失效。
  5. 多人時每個查詢都要帶「目前使用者」條件（E8 A01）；需要的話把 `user_id` 加進資料表。
  6. 忘記密碼：由管理員用 CLI 重設（本機工具不寄信）。
  7. 安全事件記 log（E8 A09）。

#### 之後擴充：Google 帳號登入（`ACCESS_MODE=google`）
- **做法**：用 Google 的 OpenID Connect（「使用 Google 帳號登入」）：在 Google Cloud 建立 OAuth 用戶端（網頁應用程式類型），回呼網址設為 Tailscale 的 HTTPS 網址；登入後只取得使用者的 email 與名稱，比對 `.env` 的允許清單（`ALLOWED_EMAILS` 或網域）才建立 session；程式**不接觸 Google 密碼**；client secret 只放 `.env` 或 `~/.config/<專案>/`（權限 600）。可用 Authlib 等套件。
- **要注意的區別**：這和 `chhskel_teacher` 專案用的 Google OAuth 不同。那個是「代表使用者存取 Google 服務的 API」（Classroom、Drive，`InstalledAppFlow` 取得並更新 token 存在 `~/.config/chhskel_teacher/token.json`）；這裡是「用 Google 帳號證明身分，登入我們自己的網站」。兩者可以並存，但 scope、token 存放與失效處理不同，不要混用。
- **限制**：OIDC 需要 HTTPS 的固定回呼網址（Tailscale serve 可以提供）；只在 127.0.0.1 使用時用模式一就夠了。

#### 參考：BART 研究施測系統的做法（模式二的另一種實作）

- **專案**：`~/Downloads/BART/<BART 專案資料夾>`（不是用母版開的）。架構是 GitHub Pages 上的單一 `index.html`（施測網頁）＋綁在 Google 試算表上的 Apps Script 網頁應用程式（`gas/Code.js`，接收資料寫進試算表），另有 E-Prime 版用 curl 上傳到同一個後端。
- **它有兩層「通行碼」，用途不同**：
  1. **施測人員 PIN（畫面鎖）**：網頁開啟先到「施測人員登入」畫面，輸入 PIN 才進管理畫面（設定、預覽題目、下載資料）。網頁內建一組**預設 PIN 的 SHA-256**（`DEFAULT_PIN_HASH`），每台電腦可在設定裡改成自己的 PIN（雜湊存在那台瀏覽器的 localStorage；清除瀏覽資料後回到預設 PIN）。這就是「用預設 token 進入系統」。
  2. **上傳通行碼 TOKEN（真正的權限）**：存在 Apps Script 的「指令碼屬性」`TOKEN`，**不寫在程式碼裡**（v2.2 以前寫死成 `'CHANGE-ME-…'`，之後改掉並附遷移步驟）；**沒設定 TOKEN 時拒絕所有上傳**（fail closed）；每台施測電腦第一次由人手輸入，存在那台瀏覽器；網頁版與 E-Prime 版用同一組。Apps Script 網址不是機密，內建在網頁裡，免得每台電腦手動貼。
- **要分清楚的安全性**：
  - PIN 只在瀏覽器端比對，網頁原始碼公開在 GitHub Pages 上，懂技術的人可以繞過，短 PIN 的 SHA-256 也能被暴力猜出。所以它是**防止受試者誤入管理畫面的畫面鎖**，不是安全機制；它能成立，是因為網頁本身不存任何受試者資料（資料都上傳到試算表），真正擋住寫入的是伺服器端的 TOKEN。
  - 規則：**前端的預設 PIN 只能擋誤觸；凡是能讀寫資料的動作，一定要在伺服器端驗證。** 預設值在第一次使用時提示更換。
- **其他值得母版採用的做法**：
  1. 設定頁有「測試連線」：用輸入的網址與 token 送一次 `ping`，成功才儲存（v2.6.1）。
  2. 離線佇列：作答資料先存 IndexedDB，網頁開啟時與每次作答後上傳未上傳的批次；斷網不會遺失資料。
  3. 批次去重：每批資料有 `batch_id`，後端記在 `_batches` 分頁，重送的批次回 `duplicate` 不重寫（等同 C8 的冪等鍵）。
  4. 後端寫入用 `LockService.getScriptLock()` 鎖住，多台電腦同時上傳不互相蓋掉（等同 C11 的跨程序鎖）。
  5. 錯誤訊息翻成白話（「通行碼錯誤（與 Apps Script 指令碼屬性 TOKEN 不同）」）。
  6. 施測時用 Wake Lock 防止螢幕休眠。
- **和本專案 token 模式的差別**：本專案的 token 換成**每台裝置的 session**（可個別撤銷、資料庫只存雜湊、錯 10 次 429）；BART 是**所有施測電腦共用一組 token**，要撤銷只能整組更換。BART 的情境（少數施測電腦、研究期間短、後端只接收寫入）用共用 token 就夠；要長期使用或裝置多時，用本專案的做法。
- **建議母版**：模式二分成兩個層級寫清楚：「畫面鎖（預設 PIN，只防誤觸，資料不能放在前端）」與「伺服器端 token（真正的權限，預設值由安裝時隨機產生或必須手動設定，沒設定就拒絕）」；BART 的測試連線、離線佇列、批次去重寫進 G7 的範本。

#### 共同規則與建議母版
- 三種模式共用同一組中介層：Host 檢查 → 請求防護（E1）→ 驗證（依模式）→ 路由；未驗證的網頁請求回登入頁（HTML），API 請求回 JSON 401。
- MCP 的 `confirm`、路徑檢查、CSP 在任何模式都不關。
- 測試範本對每種模式各跑一組：未登入被擋、登入成功、撤銷、429、CSRF。
- `new_project --with api` 時詢問存取模式（預設 `open`），之後可用 `agentctl access-mode token|login` 切換；切到 token 時自動產生 token，切到 login 時引導建立管理員帳號。
- `LOCAL_AI_ENVIRONMENT.md` 的需求確認清單（§2）加一題：「誰會用？只有你在這台電腦（open）、你的其他裝置或少數信任的人（token）、多人各自帳號（login）？」
- **出處**：使用者要求（2026-12-14）、ADR-021、023、SPEC-031 R20、SPEC-033 R9、SPEC-034 R5、SPEC-039、`chhskel_teacher/src/chhskel_teacher/adapters/google/auth.py`、BART 研究施測系統 `index.html`（`DEFAULT_PIN_HASH`、`checkPin`、`uploadPending`）與 `gas/Code.js`（`token_()`、`doPost`）。


### E15. 推送到 GitHub 前掃描秘密與個資（含整段要推出去的 commit 與歷史）

- **使用者要求（2026-12-14）**：GitHub 推送的時候，要小心是否洩漏 secret 或正式的 Gmail 之類的。
- **為什麼要在「推送」這一步把關**：commit 一旦推到公開 repo，就算之後刪掉檔案，**歷史裡還在**，任何人都能看到；也可能已被備份或索引。刪除只能靠改寫歷史＋強制推送，而且已經被複製的拿不回來。所以要在推出去之前擋。
- **現況（2026-12-14 檢查本專案）**：
  - `pre-commit`：用正規表示式擋常見的 key 格式（Google `AIza…`、GitHub `ghp_…`、OpenAI／Anthropic `sk-…`、AWS `AKIA…`、Slack `xox…`、私鑰），以及 `.env`、`.pem`、`.key`、`.clasprc.json` 等檔名。**不檢查 email、姓名、學號、真實課程等個資**；而且只檢查「這次加入的行」，用 `--no-verify` 或其他工具建立的 commit 不會被檢查。
  - `pre-push`：**只檢查使用者有沒有同意推送**（`ALLOW_PUSH=1`），完全不掃描要推出去的內容。
  - `tests/test_public_repo_hygiene.py`：只檢查 `.env.example` 與網頁靜態檔裡的 email，`docs/`、`tests/`、程式註解與歷史都沒檢查。
  - **掃描結果**（工作區、完整 git 歷史含所有 commit 內容與訊息；只在本機比對、只看數量）：
    - 使用者的真實 email、姓名（中文與拼音）、學號：0 次；gmail：0 次；key 與 token 格式：0 次；`.env` 與金鑰檔：從未提交。
    - commit 的作者與提交者 email 全部是 GitHub 的 noreply 位址（`users.noreply.github.com`），沒有用真實信箱。這點很重要：**每個推上去的 commit 都會公開作者 email**，用真實 Gmail 設定 `git config user.email` 就等於公開它。
    - **有問題的**：疑似真實的課號與課名（本檔刻意不寫出值）出現在 3 個測試檔與 2 個程式檔的註解與測試資料中（`tests/test_obsidian_sync.py`、`tests/test_remote_notebook_match.py`、`tests/test_note_studio_spec043.py`、`entrypoints/mcp_queue_tools.py`、`services/remote_notebook_match.py`），違反本專案「範例、測試、文件一律去識別化，禁止寫入真實課程」（ADR-027、PROJECT_RULES）；程式註解也寫了學校縮寫與圖書館 EBSCO 帳號代碼（`adapters/literature/airiti.py`、`ebsco.py`、`browser.py`，以及 `tests/literature/test_literature.py`），而 ADR-013 規定學校網域不寫死在程式碼。這些都已在公開 repo 的歷史裡。
    - 本檔先前也把另一個專案的資料夾名稱（含學校縮寫與課號）寫進 E14、G7 並已推送；2026-12-14 已在本檔改成 `<BART 專案資料夾>`，但舊版仍在歷史裡。
    - **處理結果（2026-12-14，使用者選擇「換成虛構值」、不改寫歷史；記為 ISSUE-108，已規避）**：測試與註解中的課號課名改成虛構的 `CP91001`／範例研究法（保留「研究法」三字，相似度排序測試才有原本的意義）與專案規則裡的虛構範例 `CP90000`／細胞生理學；學校改成 the library／`example.edu`；EBSCO 代碼改成「設定在 `.env` 的 `EBSCO_PROFILE`」，測試用 `demo123`；受影響的 48 個測試與全部 855 個快速測試通過。**教訓**：去識別化不要用「把真實值換一個數字」（例：真實課號的 3 換成 9），容易被反推；一律用和真實值無關的虛構值，對照表只存在本機 denylist。
- **建議做法**：
  1. **pre-push 掃描「要推出去的全部 commit」**：hook 收到要推送的範圍（`<遠端舊 sha>..<本機新 sha>`），對這段範圍內每個 commit 的**完整內容、commit 訊息、作者與提交者 email**掃描；有任何命中就擋下並列出位置（檔名、行號、commit），不顯示秘密本身。
  2. **掃描規則分三類**：
     - **秘密**：用成熟的掃描工具（gitleaks 或 trufflehog，屬於 Go 程式，比照 F10 用 `scripts/test_tools.py` 下載到 `.tools/` 並核對檢查碼），加上專案自己的規則。
     - **email**：所有 email 都要在允許清單內（`example.com`、`users.noreply.github.com`、`noreply.github.com`、工具的 noreply 位址），其他一律擋。
     - **個人識別資料**：真實姓名、學號、真實課號與課名、學校、帳號 id 等寫在**不進 git 的本機清單**（例：`~/.config/<專案>/denylist.txt`，權限 600；清單本身就是個資，不能放進 repo），hook 讀它比對。
  3. **作者 email 檢查**：`git config user.email` 不是 noreply 或允許清單時，pre-commit 就擋下並提示改用 GitHub 的 noreply 位址；GitHub 設定開啟「Block command line pushes that expose my email」。
  4. **CI 也掃一次**：GitHub 的 secret scanning 與 push protection 開啟（公開 repo 免費）；CI 加 gitleaks 步驟掃整段歷史，作為第二道防線。
  5. **測試與範例資料一律用虛構值**：課號用 `CP__90000` 這類明顯虛構的、名稱用中性詞；`test_public_repo_hygiene.py` 擴大到整個 repo（docs、tests、程式註解），並讀本機清單比對。
  6. **已經推上去的怎麼辦**：先**換掉**可能外洩的秘密（換 token、改密碼），這比刪除重要；個資類由使用者決定是否改寫歷史（`git filter-repo` 移除後強制推送，所有 clone 要重拉；已被複製或快取的無法收回），改寫前先備份並列出影響。
  7. **記錄外洩時不能把值寫出來**：寫 ISSUE、TEMPLATE_FEEDBACK、ROADMAP 或回覆使用者時，只寫「出現在哪些檔案、幾次、哪一類」，不寫出秘密或個資本身，否則又把它寫進一份新的文件（本檔撰寫 E15 時曾犯這個錯，已移除）。掃描腳本的輸出也只顯示數量與位置。
  8. **Agent 的推送流程**：使用者說「推上去」時，Agent 先列出要推的 commit、跑上面的掃描、貼出結果（命中數 0 才推）；有命中先停下來問。
- **建議母版**：`pre-push` 範本加範圍掃描與 email 允許清單；`scripts/test_tools.py` 範本加 gitleaks；`doctor` 檢查 `user.email` 與本機 denylist 是否存在；`new_project` 時設定 noreply email 並提示建立 denylist；`test_public_repo_hygiene.py` 範本掃整個 repo；AGENTS.md「推上去」流程加「先掃描並貼結果」。
- **出處**：使用者要求（2026-12-14）；`.agents/hooks/pre-commit`、`.agents/hooks/pre-push`、`tests/test_public_repo_hygiene.py`；2026-12-14 本機掃描結果；ADR-013、ADR-027、PROJECT_RULES。


### E16. 所有帳號、密碼、token 只放 `.env`，程式裡不能出現

- **使用者要求（2026-12-14）**：所有要用到的帳號、密碼、token 之類的，不要出現在程式，全部都寫在 env 之類的檔案。
- **和現有規則的關係**：核心規則 5 已規定「API key／token 只放 `.env`，只在 config 層讀取；憑證檔放 `~/.config/<專案>/`（權限 600）」。這條把範圍講得更清楚、並加上檢查工具，避免只靠記得。
- **範圍（這些都算，都不能寫在程式、測試、前端或預設值裡）**：
  - 密碼、token、API key、client secret、私鑰、webhook 網址中的金鑰。
  - **帳號與機構識別碼**：登入帳號、email、機構的帳號代碼（例：圖書館 EBSCO profile、OpenAthens 網域）、Google Cloud 專案或 OAuth client id、Apps Script 部署 ID、Notebook id 之類能對到某個真實帳號的值。
  - **PIN 與它的雜湊**：雜湊也不行，短 PIN 的雜湊能被暴力猜出（E14 的 BART 例子：網頁程式內建 `DEFAULT_PIN_HASH`）。
  - 例外：明顯虛構的測試值（`s3cret-token`、`a@b.c`、`example.com`）可以寫在測試裡。
- **放哪裡**：
  - 一般秘密與帳號：專案的 `.env`（權限 600、不進 git，E3）；只有 config 層讀取（C1），其他層從參數拿。
  - 登入後產生的憑證檔（cookie、`storage_state.json`、OAuth token）：`~/.config/<專案>/`，資料夾 700、檔案 600（ADR-002、E5）。
  - 沒有 `.env` 的環境：Apps Script 用「指令碼屬性」（BART 的上傳 TOKEN 就是這樣做的，G7）；CI 用 GitHub Secrets；靜態網頁**不能放任何秘密**，需要秘密的動作一律在伺服器端做。
  - `.env.example`：列出所有鍵、說明用途，值留空或用明顯的範例（`example.com`），不放真值（`test_public_repo_hygiene.py` 檢查）。
- **程式怎麼寫**：
  - 設定類別的帳密欄位預設值一律空字串、`repr=False`（印出設定時不會露出來）。
  - **缺少就拒絕，不用預設值頂替**：需要帳密的功能在設定缺少時明確報錯或停用，並告訴使用者「請在 `.env` 設定 XXX」，不能退回寫死的預設帳號或預設密碼（BART 的「沒設定 TOKEN 就拒絕所有上傳」是好例子）。
  - 不把帳密寫進 log、錯誤訊息、回應內容（C16、C17 的遮蔽）。
  - 使用者在對話中提供帳密時，Agent 只寫進 `.env`，不寫進程式、文件或 commit，也不在回覆裡重複顯示（E11 第 11 點）。
- **2026-12-14 檢查本專案**：
  - **合規**：`src/` 沒有寫死的密碼或 token（唯一命中的 `credentials: 'include'` 是瀏覽器的 fetch 參數）；`config/settings.py` 的 `http_api_token`、`http_login_password`、`library_password` 等欄位預設都是空字串且 `repr=False`；`.env.example` 的帳密欄位都留空；測試只用虛構值。
  - **要改**：文獻轉接器的程式註解寫了圖書館的 EBSCO 帳號代碼與學校網域（E15，ROADMAP R-15）；登入模式的密碼在 `.env` 是明文、比對時沒有雜湊（E14、E8 A04，ROADMAP R-02）。
- **檢查工具**：
  1. `code-review-guard` 加規則：名稱含 `password／passwd／secret／token／api_key／client_secret／pin` 的變數被指定為非空字串常值、或出現非允許網域的 email 時，CRITICAL 擋下（測試目錄只允許明顯虛構值）。
  2. `agentctl doctor` 檢查：程式用到的每個環境變數都列在 `.env.example`；`.env` 權限是 600；`.env.example` 沒有真值。
  3. pre-commit 與 pre-push 的秘密與個資掃描（E15）。
- **建議母版**：把上面「範圍」「放哪裡」「缺少就拒絕」寫進 `AGENTS.md` 核心規則 5 的說明與 `ENVIRONMENT_AND_DEPENDENCIES.md`；`code-review-guard` 與 `doctor` 加上述檢查；GAS 範本（G7）用指令碼屬性、不內建預設 PIN 或 token。
- **出處**：使用者要求（2026-12-14）；核心規則 5；ADR-002、ADR-013；`config/settings.py`、`.env.example`；E14 的 BART 例子。

## F. 測試與 CI

### F1. 測試隔離守衛 `tests/__init__.py`

- **真實案例**：CLI 測試直接讀寫真實資料庫（ISSUE-015）；斷網跑測試時，有一個測試嘗試連線 Google 12 次，檢查後發現 79 個測試檔有 55 個指向使用者真實的登入資料夾（ISSUE-094）。原因是設定的預設值寫死真實資料夾，測試大多沒另外指定；CI 上沒有這個資料夾，所以 CI 從沒發現。測試在本機「能過」不代表安全——可能正用著真帳號與額度。
- **做法**（`tests/__init__.py`，約 80 行，可直接當範本）：
  1. 建立暫存資料夾（結束時刪除），把 `DATA_DIR`、登入資料夾（本專案是 `NOTEBOOKLM_HOME`）指向它，並設 `NBS_TESTING=1`。
  2. 讓 `load_config()` 不讀專案 `.env`（否則 `.env` 的 DATA_DIR 會勝出）。
  3. 改寫 `socket.socket.connect`：只允許 127.0.0.1／::1／localhost，其他一律拋錯並提示「用 fake」；設 `NBS_ALLOW_NETWORK=1` 才放行（只給刻意的手動檢查，不准進 CI）。
  4. 測試指令必須 `discover -s tests -t .`（B8），守衛才會先載入。
  5. 設定類別的預設路徑改成建立時讀環境變數（C1），守衛才換得掉。
- **怎麼發現這類問題（檢查方法）**：ISSUE-094 是「關掉網路跑一次完整測試」才發現的。建議定期（例如每次大改或發版前）做一次：關閉 Wi-Fi 或在守衛中開「只記錄不擋」模式（例如 `NETWORK_AUDIT=1`：把每次對外連線的 host:port 與呼叫的測試名記到 log，而不是拋錯），跑完列出所有嘗試連外的測試，逐一改成 fake。守衛的錯誤訊息本身就寫出目標位址，方便定位。
- **防回歸**：`tests/test_test_isolation.py`：對外連線一定被擋、預設路徑是暫存、沒有測試寫死真實資料夾、所有設定檔與框架腳本裡的測試指令都含 `-t .`。
- **建議母版**：`init_project` 產生這個 `tests/__init__.py`（環境變數名稱依專案替換）與 `test_test_isolation.py`。
- **出處**：ISSUE-015、094、ADR-024、SPEC-034 R1–R2、簡報附錄 B-3；延續私人 repo 2026-12-02。

### F2. 完整 CI 範本

- **本專案的 `.github/workflows/ci.yml`**（可直接當範本）：
  - 全域 `permissions: contents: read`；`push` 只在 main、PR 用 `pull_request`；Actions 用 SHA 鎖版（E7）。
  - **check job**：`uv sync --locked` → `pnpm install --frozen-lockfile` → `tsc -p jsconfig.json`（D5）→ `pnpm audit --audit-level=high` → `agentctl tree --check`（目錄樹已提交且最新）→ `agentctl check`（註解、分層、秘密、依賴、lint、型別）→ `coverage run scripts/test_fast.py`（F7）→ `coverage report`（`fail_under`）→ `coverage_floors.py`（F4）→ `pip-audit --skip-editable` → `spec_trace.py`（B1）→ `feature_inventory.py --check` 與 `gen_api_types.py --check`（產生檔沒過期）→ `db_migration_check.py`（C10）→ `agentctl audit --verify`（Agent 署名，只警告）。
  - **e2e job**（平行）：快取 `~/.cache/ms-playwright`（key 含 `uv.lock` 雜湊）→ 沒命中才 `playwright install --with-deps chromium webkit`，命中時只裝系統函式庫 → `unittest discover -s tests/e2e -t . -b -v`。需要真瀏覽器的測試在本機沒有瀏覽器時跳過並說明原因（`tests/browser_support.py`），不是失敗。
  - **pages.yml**：見 D15。
- **真實案例**：CI 曾因沒安裝瀏覽器、Jekyll 把 `{{` 當樣板而連續失敗卻沒人發現（ISSUE-081）；發版 commit 因 `uv.lock` 版本沒更新而失敗（B7）。
- **建議母版**：`init_project` 依 `--with` 選項產生這份 CI，沒有網頁的專案省略前端與 e2e 步驟；`docs/.nojekyll` 預設存在。
- **出處**：`.github/workflows/ci.yml`、SPEC-031 R1、R6–R9、SPEC-032 R4、R13、R27、R31、SPEC-033 R3、SPEC-034 R3、SPEC-037 R3、ISSUE-081；延續私人 repo 2026-12-02。

### F3. `scripts/ci_status.py --wait`：推送後一定看 CI

- **真實案例**：11/30 起多次推送後 CI 一直失敗、示範網站沒更新，本機全過所以沒人發現（ISSUE-081）；12/13 起又因 ESP32 連線錯誤連續紅燈 4 次（ISSUE-102）。規則早就寫了「推送後一定看 CI」，但 AI 和使用者都沒照做——規則寫進文件不等於會被執行（簡報附錄 B-7）。另外第一版腳本沒限定分支，把 Dependabot 分支較新的 run 當成 main 的結果（ISSUE-088）。
- **做法**（`scripts/ci_status.py`，159 行）：用 `gh run list --branch <目前分支>`，每個 workflow 取最新一筆；`--wait` 等到目前 HEAD 的每個 workflow 都出現並完成；任一失敗 exit 1，`gh` 沒裝或沒登入 exit 2；README 放 CI 徽章。
- **建議母版**：
  1. 把 `ci_status.py` 放進框架，`agentctl commit --push` 與 `closeout` 推送後**自動執行 `--wait`**，失敗就在終端機與交接看板標紅，讓檢查變成「不看就不能繼續」，而不是靠習慣。
  2. `agentctl status` 開工時顯示最近一次 CI 結果。
- **出處**：ISSUE-081、088、102、SPEC-031 R3、SPEC-033 R1、簡報附錄 B-7、C-8；延續私人 repo 2026-12-02。

### F4. 覆蓋率總門檻＋個別模組下限

- **做法**：`pyproject.toml` 的 `[tool.coverage.report] fail_under = 82`（2026-12-02 基準 84%，低於 82% 就失敗，`[tool.coverage.run]` 開 branch 覆蓋）。總門檻會掩蓋「某個模組幾乎沒有測試」，所以另有 `[tool.coverage_floors]` 列出曾經幾乎沒測試的模組與各自的下限（例：`literature/notebook_service.py = 80`），`scripts/coverage_floors.py` 在 `coverage run` 後檢查（SPEC-033 R6）。
- **建議母版**：CI 範本內建 `fail_under`（新專案先記錄基準值，第二次設門檻）與 `coverage_floors.py`；`[tool.coverage_floors]` 預設空白。
- **出處**：SPEC-031 R7、SPEC-032、SPEC-033 R6。

### F5. 瀏覽器端到端測試範本

- **本專案的 `tests/e2e/`**：
  - `live_server.py`：在隔離資料上啟動真的伺服器（暫存 DATA_DIR、假的外部服務、獨立埠）。
  - `test_dashboard_e2e.py`：走過每一頁，要求 **CSP 違規 0、`pageerror` 0、主控台錯誤 0**；每個互動元素可用 Tab 到達且有焦點框；`contrast_failures.js` 計算深淺主題的文字對比 ≥ 4.5:1。
  - `test_study_flow_e2e.py`：有資料的完整流程（選課 → 工作室 → 閱讀器 → 測驗交卷 → 弱點複習）；檢查首頁沒有載入 pdf.js、bundle 已最小化、所有可見欄位有標籤。
  - `test_workflows_e2e.py`：加入課程精靈、文獻收集、筆記生成、佇列執行並看到產出。
  - `test_first_run_e2e.py`：**空白安裝**（沒有資料、沒登入）走過每一頁：沒有殘留「讀取中…」、沒有主控台錯誤、有登入提示、沒有人名。
  - `test_webkit_e2e.py`：用 WebKit（Safari 核心）跑研讀流程與手機頁面；沒有 WebKit 時跳過。
- **踩過的坑**：所有瀏覽器測試都先放了資料，所以沒抓到空白安裝卡在「讀取中…」（ISSUE-097）；開發機開著本機周邊服務，掩蓋了 CI 才看得到的主控台錯誤（ISSUE-102）；嚴格 CSP 下不能用字串版 `wait_for_function`。
- **建議母版**：網頁範本附 `tests/e2e/` 骨架（`live_server.py`、每頁巡覽＋三個 0 檢查、對比與焦點、第一次使用、WebKit）與 `browser_support.py`（沒瀏覽器就跳過）。
- **出處**：SPEC-031 R6、R15、SPEC-032 R9、R15、SPEC-033 R7、SPEC-035 R3、SPEC-036 R11、ISSUE-097、099、102。

### F6. 隔離的手動驗收伺服器 `scripts/isolated_server.py`

- **為什麼**：Agent 要用真實介面檢查 UI（截圖、點按鈕），但不能碰真資料；而 `.env` 的 `DATA_DIR` 永遠優先、不能用環境變數改（設計如此，避免正式環境被誤改），所以要另外的啟動方式。
- **做法**：在 127.0.0.1:8770（可 `--port` 指定）啟動網頁，所有資料放在結束時刪除的暫存資料夾；手動組 `AppConfig`（暫存資料夾、`auto_start_queue=False`、空的登入資料夾）；外部服務換成離線的 `DummyStudioClient`；預先建立一門有兩份講義的示範課程，並產生第一講的測驗、閃卡、心智圖、讀書指南，讓每一頁都有內容。
- **建議母版**：`--with api` 範本附 `isolated_server.py` 骨架與「示範資料建立函式」；PORTS 規則中每個專案登記正式、開發、隔離三個埠（G3）；`.claude/launch.json` 可加一個 `isolated` 設定。
- **出處**：PROJECT_RULES「實機驗收用隔離環境」、SPEC-030 R11；延續私人 repo 2026-11-30「隔離測試啟動器」。

### F7. 快速測試組 `scripts/test_fast.py`

- **做法**：用和完整指令一樣的方式載入測試（`discover -s tests -t .`，守衛照樣先執行），只略過 `tests/e2e/`；本專案 861 個測試約 46 秒跑完，開發中常跑。提交前跑完整指令，CI 的 check job 跑快速組、e2e job 另外平行跑。
- **建議母版**：`agentctl test --fast` 或範本附這支腳本；`[commands]` 加 `test_fast`。
- **出處**：2026-12-08 對話摘要（db22595）、簡報 p.26、`tests/test_dev_tooling.py`。

### F8. README 的數字與程式一致

- **做法**：README 寫的頁面數量、MCP 工具數、HTTP 操作數等，由 `tests/test_readme_facts.py` 和功能盤點（B11）比對，不一致就失敗（SPEC-035 R6）。
- **建議母版**：範本附這個測試骨架；`session-closeout` 提醒「改了功能數量要更新 README」。
- **出處**：SPEC-035 R6。

### F9. 外部服務的假物件與契約測試

- **做法**：
  - `tests/dummy_client.py`：一個離線的假外部服務（本專案是假的 Gemini Notebook），所有需要外部服務的測試都用它，也給隔離伺服器（F6）用；`tests/fixtures/` 放真實回應的去識別化樣本（JSON、Markdown）。
  - 一個介面有多種實作時（例：筆記生成可走 Gemini 網頁版或 Gemini Notebook），寫契約測試確認每個實作都有介面要求的全部方法（`tests/test_gemini_web_driver_contract.py`）。
  - 外部格式由 fixture 鎖住，升級外部套件前比對真實回應與 fixture（C7）。
- **建議母版**：`api-adapter-scaffold` 產生 adapter 時一併產生對應的 Dummy、fixture 目錄與契約測試骨架。
- **出處**：`tests/dummy_client.py`、`tests/fixtures/`、`tests/test_gemini_web_driver_contract.py`、ADR-020；延續私人 repo 2026-11-22。


### F10. 測試工具總覽

- **使用者詢問（2026-12-14）**：測試的時候，有哪些工具可以使用？例如 Locust 之類的。
- **說明**：依用途分類；「本專案」表示已在用，「建議」表示值得加進母版（多半作為 A4 的可選項目）。Python 工具一律 `uv add --dev`，JS 工具 `pnpm add -D`，不全域安裝（核心規則 8）。

**1. 單元與整合測試**
- `unittest`（Python 內建，本專案用）／`pytest`（生態系最大，外掛多，母版可選）：一般功能測試。
- `coverage.py`（本專案用）：覆蓋率與 branch 覆蓋；`fail_under` 與個別模組下限（F4）。
- `node --test`（本專案用）：JS 純函式測試，不需要額外套件。
- FastAPI `TestClient`（本專案用）：不開伺服器就能測 HTTP。

**2. 讓測試更可靠的輔助工具**
- `time-machine` 或 `freezegun`（建議）：固定「現在時間」，測倒數、到期、時區（ISSUE-090 這類 bug）。
- `respx`（httpx）／`responses`（requests）（建議）：假的 HTTP 回應，不連網（F1 守衛已擋網路，這些讓假回應更好寫）。
- `vcrpy`（選用）：把一次真實 API 回應錄下來重播；錄好的檔要去識別化。
- 本專案的 `DummyClient`＋fixtures（F9）：外部服務的假物件。

**3. 找出測試沒想到的情況**
- `hypothesis`（建議）：屬性測試（property-based testing），自動產生大量輸入找邊界錯誤；適合解析器（課程代碼、檔名、路徑檢查、APA 解析）。
- `mutmut`（選用）：變異測試，故意改壞程式看測試有沒有抓到，用來檢查「測試是不是只跑過、沒真的斷言」——正好對應「AI 寫的測試看起來有、其實沒檢查」的風險。
- `schemathesis`（建議，有 HTTP API 的專案）：讀 OpenAPI 自動對每個端點送各種輸入，找 500 錯誤與不符合宣告的回應（ISSUE-084 這類問題會被它抓到）；也可當 CRUD 測試矩陣（C18）的補充。

**4. 瀏覽器與介面**
- `Playwright`（本專案用）：端到端測試，Chromium 與 WebKit（F5）；也能截圖。
- `axe-core`（建議）：注入頁面做無障礙檢查（A4、D8）。
- Playwright 截圖比對（`toHaveScreenshot`，或 Python 用 `pixelmatch` 類套件）（建議）：視覺回歸，三種尺寸 × 兩種模式（A6）。
- `Lighthouse`（選用）：載入效能、無障礙、PWA 的分數報告（D6、D10）。

**5. 效能與負載**
- `Locust`（建議，Python）：用 Python 寫使用者行為，模擬很多人同時使用，看回應時間與錯誤率；有網頁介面。
- `k6`（選用，JS 腳本）：同樣是負載測試，適合寫成 CI 中的門檻（例：p95 < 500 ms）。
- `pytest-benchmark`（選用）：單一函式的效能基準，防止某次修改讓它變慢。
- 對本機個人工具，負載測試的重點不是很多人，而是「網頁＋MCP＋背景工作同時跑」不會卡住或連線耗盡（ISSUE-023 的連線池耗盡就是這類）。

**6. 資安與依賴**
- `pip-audit`、`pnpm audit`（本專案用）：已知漏洞（E7）。
- `bandit`（建議，本專案手動跑過）：Python 程式的常見資安問題（`shell=True`、字串 SQL、不安全的反序列化）。
- `semgrep`（建議）：規則式靜態掃描，可寫專案自己的規則（例：禁止 `except: pass`、禁止 `datetime.now(UTC).date()`）。
- `OWASP ZAP`（選用）：對執行中的網頁模擬攻擊（baseline 掃描），只對隔離伺服器（F6）跑。
- `pip-licenses`（建議）：授權檢查，擋 AGPL（E7）。

**7. 程式品質（本專案已在 `agentctl check`）**
- `ruff`（lint 與格式）、`mypy --strict`（Python 型別）、`tsc`（JS 型別，D5）、`code-review-guard`（註解、分層、函式大小、技術債上限）、`spec_trace.py`（B1）、`db_migration_check.py`（C10）。

- **要不要用 uv 安裝**（使用者詢問，2026-12-14）：**Python 工具用 uv，但不是每個工具都是 Python 套件**：
  - **用 `uv add --dev`**（裝在專案的 `.venv`、版本鎖在 `uv.lock`，CI 用同一版）：pytest、coverage（本專案已裝）、pip-audit（已裝）、time-machine、respx、vcrpy、hypothesis、mutmut、schemathesis、Locust、pytest-benchmark、bandit、semgrep、pip-licenses、pytest-bdd、Playwright 的 Python 套件、axe-playwright-python。
  - **偶爾才跑的可以用 `uvx <工具>`**（暫時環境，不寫進專案依賴，例：`uvx bandit -r src`）；但要進 CI 的一律 `uv add --dev`，版本才固定。
  - **JS 工具用 `pnpm add -D`**（`pnpm exec` 執行）：TypeScript 與 openapi-typescript（本專案已裝）、axe-core、Lighthouse、pixelmatch。
  - **不是套件、要另外處理的**：Playwright 的瀏覽器本體用 `uv run playwright install chromium webkit` 下載（存到 `~/.cache/ms-playwright`，不在 uv 管理範圍）；k6（Go 程式）與 OWASP ZAP（Java 程式）不能用 uv 或 pnpm 安裝，核心規則 8 禁止全域安裝，所以建議用 Docker 映像執行（本機目前沒有 Docker），或由腳本下載到專案內被 git 忽略的 `.tools/` 資料夾。負載測試優先用 Locust（Python、可用 uv），就不需要 k6。
- **本專案 2026-12-14 實際安裝結果**（使用者要求「列出所有需要的工具，要用到的全部都安裝」）：
  - **已用 `uv add --dev` 裝進專案**（版本鎖在 `uv.lock`）：time-machine 3.6.0、respx 0.23.1、hypothesis 6.173.3、schemathesis 4.36.0、locust 2.48.0、bandit 1.9.4、pip-licenses 6.0.2、axe-playwright-python 0.1.10（內含 axe-core，所以不需要另外用 pnpm 裝 axe-core）。安裝前後比對 `uv export`：既有 83 個套件的版本一個都沒變，新增 42 個（都是這些工具的依賴）。
  - **semgrep 不能裝進專案**：它目前的版本和專案既有依賴衝突，uv 只能退回 2022 年的 0.86.3，而那一版建置失敗。改用 `uvx semgrep@1.189.0 …` 在獨立環境執行（版本固定、不影響專案）。**教訓**：大型掃描工具先用 `uvx` 試，確定不衝突才 `uv add --dev`。
  - **驗證**（實際輸出）：8 個工具都能匯入、`--version` 正常；`bandit -r src` 結果 High 0、Medium 6、Low 20，6 個 Medium 都是 B310（`urlopen` 的網址協定），網址都是程式寫死的（Google Fonts、Ollama、本機 Chrome 除錯埠、網頁搜尋、Gemini 登入檢查），和 ISSUE-100 記錄的「已確認安全的 urlopen」同類；`pip-licenses` 找不到 GPL／AGPL 套件；axe 在故意寫錯的測試頁抓到 6 個無障礙問題，確認可用；裝完後快速測試 848 個通過（47.8 秒）、`agentctl check` 通過。
  - **已具備、不用再裝**：Playwright 的 Chromium 與 WebKit 瀏覽器本機已下載（`~/Library/Caches/ms-playwright/`），CI 由 `playwright install` 安裝並快取。
  - **原則：需要裝到專案外面的東西，列出來讓使用者選**（使用者要求：「這些可以告訴我，我選擇要不要安裝」）。能裝在專案內（`uv`、`pnpm`、`.tools/`）的照規則裝；需要系統管理員密碼、同意授權條款、或裝到整台電腦的（例：Docker Desktop、Homebrew 套件），Agent 只列出用途、大小、替代做法，由使用者決定，Agent 不自己裝。
  - **選用工具：使用者選擇全部安裝（2026-12-14）**：
    - **用 `uv add --dev`**：pytest 9.2.0（schemathesis 已帶入）、mutmut 3.10.0、pytest-benchmark 5.3.1、pytest-bdd 9.0.1、vcrpy 9.4.2。安裝前後比對，既有套件版本都沒變。pytest 可以直接執行本專案的 unittest 測試，`tests/__init__.py` 的隔離守衛照常生效（`test_test_isolation` 在 pytest 下通過）。
    - **用 `pnpm add -D`**：Lighthouse 13.8.0；`pnpm audit --audit-level=high` 沒有已知漏洞。
    - **k6、OWASP ZAP**：不裝 Docker Desktop（要系統管理員密碼與同意授權條款，只能由使用者本人做，也違反「不全域安裝」）。改由新腳本 `scripts/test_tools.py` 從官方 GitHub 釋出下載到專案內、被 git 忽略的 `.tools/`：k6 v2.4.0（macOS arm64，約 31 MB）、ZAP 2.17.1 跨平台版（約 304 MB）。本機沒有 Java，ZAP 需要 Java，所以腳本同時下載 Temurin Java 21 JRE（約 48 MB，也在 `.tools/`，不裝到系統）。
    - `scripts/test_tools.py` 的做法（可直接搬進母版）：版本與官方公布的 SHA-256 寫死在腳本裡，下載後核對，不符就刪除；只接受轉址到 github.com 與 GitHub 的檔案主機；解壓前檢查每個成員都留在目標資料夾內、連結不指向外面（ISSUE-100 的教訓）；先解到暫存資料夾、成功才換上；下載每 10% 記一行進度（C17）；已安裝就跳過，可以重跑；`run zap` 會自動把 `JAVA_HOME` 指到 `.tools/` 裡的 Java。指令：`uv run python scripts/test_tools.py install｜status｜run <工具> -- <參數>`。測試：`tests/test_test_tools.py`（7 項，離線：檢查碼不符、`../` 路徑、外指連結、清單都是官方網址）。
    - 新增 `.gitignore`：`.tools/`、`mutants/`（mutmut）、`.benchmarks/`（pytest-benchmark）、`.hypothesis/`（hypothesis）。
    - **實際驗證**（2026-12-14）：三個下載檔的 SHA-256 都核對通過（k6 4 秒、ZAP 約 2 分鐘、Java 5 秒）；`run k6 -- version` 顯示 `k6 v2.4.0`；Java 顯示 `openjdk 21.0.13.1 LTS`；`run zap -- -cmd -version` 顯示 `2.17.1`；Lighthouse 用 Playwright 的 Chromium（`CHROME_PATH`）對本機 127.0.0.1 測試頁產生報告成功；裝完後快速測試 855 個通過、`agentctl check` 通過。
    - **踩到的坑**（ISSUE-110，已根治）：ZAP 第一次執行時把設定與外掛寫到使用者家目錄的 `~/Library/Application Support/ZAP`（跑出專案外）。修正：腳本執行 ZAP 時預設加 `-dir .tools/zap-home`，資料留在專案內；那次產生的資料夾（414 個檔案，全部是當次建立）已移到垃圾桶。**通則**：外部工具常把設定寫到家目錄，下載到 `.tools/` 時要一併把它的資料夾參數（`-dir`、`--config`、`XDG_*`、`HOME`）指到 `.tools/` 底下。
    - **建議母版**：`--with web` 或 `[testing.optional]` 開啟負載與資安掃描時，附 `scripts/test_tools.py` 範本（依作業系統與 CPU 選下載檔）；`ENVIRONMENT_AND_DEPENDENCIES.md` 加一條「不是 Python／npm 套件的工具，下載到專案內 `.tools/` 並核對官方檢查碼，不全域安裝」。
  - **還沒做的**：這些工具已安裝，但還沒寫進測試與 CI（例：用 hypothesis 測課程代碼與路徑解析、用 schemathesis 跑 `/openapi.json`、e2e 加 axe 檢查、CI 加 bandit 與 pip-licenses）。這屬於本專案 ROADMAP 的後續工作。
- **CI 怎麼跑這些工具**：輕量的（bandit、pip-licenses、hypothesis、respx、time-machine、schemathesis 對 OpenAPI、axe）放進每次推送的 CI；重量的（OWASP ZAP 對執行中網頁的掃描、k6 或 Locust 負載測試、mutmut 變異測試、Lighthouse）另開一個每週排程或手動觸發的 workflow（例：`extended-tests.yml`，`schedule` 與 `workflow_dispatch`），結果寫成報告上傳為 artifact，失敗時一樣要有人看（F3）。`.tools/` 用 `actions/cache` 快取（key 用 `scripts/test_tools.py` 的雜湊，版本一改就重新下載），CI 是 Linux，腳本要依作業系統與 CPU 選對下載檔與檢查碼。
- **建議母版**：`testing/` 新增 `tools.md`（就是本節），並在 `[testing.optional]`（A4）對應開關；預設啟用 `time-machine`、`respx`、`hypothesis`、`schemathesis`（有 API 時）、`axe-core`（有網頁時）、`bandit`、`pip-licenses`，其他依需要開啟。
- **出處**：使用者詢問（2026-12-14）、A4、ISSUE-023、084、090。

## G. 安裝、更新與維運

### G1. `install.sh` 與 `update.sh`

- **`scripts/install.sh`**（核心規則 14）：1. 檢查 git、uv 是否存在（缺少時給安裝建議後停止，不做全域安裝）；2. `agentctl doctor --fix`（啟用 git hooks、沒有 `.env` 時由 `.env.example` 建立但不覆蓋、建立 DATA_DIR）；3. `agentctl setup --install`（依 lock 檔安裝到專案內）；4. `alembic upgrade head`；5. `init-data`（建立資料夾結構）。可重複執行，每一步只補缺不覆蓋。
- **`scripts/update.sh`**：1. 預設快轉到**最新的發布版本標籤**（已驗收的版本），`--main` 才拿 main 最新，`--no-pull` 只做後面步驟；只快轉，有本機修改或分歧時直接停止，不合併、不覆蓋；2. 依 lock 同步依賴；3. 網頁伺服器還在執行就先停（遷移前必須關）；4. 用 SQLite backup API 備份資料庫到 `DATA_DIR/backups/db-<時間>/`；5. `alembic upgrade head`（只做向下相容的遷移）；6. 補建缺少的資料夾。不讀寫 `.env`、不刪除 DATA_DIR 內任何檔案。
- **回到前一版**：README 寫步驟（回到上一個標籤＋`db-restore` 更新前的備份），由 `rollback_drill.py` 演練過（C10）。
- **測試**：`tests/test_install_scripts.py`。
- **建議母版**：母版的 `install_and_update.md` 有規範但沒有 `update.sh`；範本附這兩支腳本（依 `--with db` 決定是否有遷移與備份步驟）與測試。
- **出處**：核心規則 14、SPEC-034 R4、R6、ADR-024 §3、簡報 p.33。

### G2. macOS 一鍵開啟的 App 與開機自動啟動

- **一鍵開啟**（使用者原話：「有沒有可能可以直接點擊打開，方便使用者？」）：`scripts/launch_app.sh`：伺服器沒在跑就在背景啟動（log 寫到 `DATA_DIR/logs/launcher.log`）→ 等 `/api/status` 回應 → 用 Chrome 的 App 模式（`--app`）全螢幕開啟，沒有網址列與分頁（專注模式），沒有 Chrome 就用預設瀏覽器。`scripts/build_mac_app.sh` 用 `osacompile` 包成 `~/Applications/<名稱>.app`，雙擊即可，可拖到 Dock；用登入 shell（`zsh -l`）才載入 PATH，輸出導向 `/dev/null` 並放背景，App 才會立刻結束。專案資料夾搬家後重新執行即可。
- **開機自動啟動**（SPEC-036 R12）：背景工作（監看資料夾、每週備份、排程、額度重置後續跑）只在伺服器開著時才跑。`scripts/autostart.py install|uninstall|status|print` 安裝每個使用者自己的 LaunchAgent，登入時啟動網頁伺服器（只綁 127.0.0.1），當掉自動重啟；不執行 `install` 就什麼都不裝，`uninstall` 完全移除。
- **macOS 通知**：背景發現事件（講義遺失、講義更新、工作完成）時發系統通知（`adapters/system_notify.py`）。
- **建議母版**：`--with api` 範本附這三支腳本（名稱與埠號自動替換），文件註明只支援 macOS、Windows 用網頁本身。
- **出處**：`scripts/launch_app.sh`、`build_mac_app.sh`、`autostart.py`、SPEC-029、SPEC-036 R12、簡報 p.14；延續私人 repo 2026-11-01。

### G3. 埠號管理

- **做法**：全機埠號以 `~/Desktop/projects/00 init_dev_env/PORTS.md` 為唯一總表，用新埠號前先查表並更新；每個專案登記三個：正式（本專案 8768）、開發驗證（8769）、隔離測試（8770）；伺服器啟動時若埠號被其他程式占用，在 log 列出是哪個程式並停止（`entrypoints/port_check.py`，檢查時要和 uvicorn 一樣設 `SO_REUSEADDR`，只是 TIME_WAIT 不算占用，ISSUE-027）。
- **建議母版**：母版 v3.6.0 已有自動分配埠號；建議改為一次分配三個連號並寫進 `.agents/project.toml` 的 `[web]`，`isolated_server.py` 與 `.claude/launch.json` 自動使用。
- **出處**：PROJECT_RULES §2、ISSUE-027；延續私人 repo 2026-11-01。

### G4. 自動產生 Agent 工具設定檔

- **本專案的檔案**：
  - `.claude/launch.json`：Claude Code 桌面 App 的預覽伺服器設定（`uv run <專案> web`、埠號、`http://127.0.0.1:<埠>`），Agent 用 `preview_start` 一鍵開啟並驗證網頁。
  - `.vscode/mcp.json`：讓 VS Code／Copilot 連到本專案的 MCP 伺服器（`uv run <專案>-mcp`）。
- **建議母版**：`--with api` 時自動產生這兩個檔（埠號用 G3 的開發埠），並在 `agentctl sync` 時一起更新；Claude Code、Antigravity、Cursor 的 MCP 設定也可由 A1 建議的 `connect_mcp.py` 寫入。
- **出處**：`.claude/launch.json`、`.vscode/mcp.json`。

### G5. 資料保留政策

- **做法**：刪除一律先移到 `DATA_DIR/deleted/`（B4）；設定頁列出 `deleted/` 中超過 90 天的項目與大小，由使用者決定清除（SPEC-031 R23）；匯出檔超過 30 天移到 `deleted/exports/`（ISSUE-101，否則會一直累積）；每週備份只留最近 8 份，較舊的移到 `deleted/backups/`（SPEC-032 R23）；「資料照護」卡片顯示 study／deleted／state／backups／logs 的磁碟用量（SPEC-032 R25）。
- **建議母版**：`env/data_dir_layout.md` 加「保留政策」一節（每個資料夾的保留期限與清理方式）；範本附 `data_retention.py` 與排程註冊。
- **出處**：SPEC-031 R23、SPEC-032 R23、R25、ISSUE-101。

### G6. 加密的異地備份

- **做法**：`backup-export --to <資料夾>` 產生需要密碼才能解開的備份檔（`.nbsbak`，含資料庫與設定）；不能寫到 iCloud（`Mobile Documents`）路徑（呼應母版的 iCloud 規則：使用者沒明確要求就不用）；`backup-restore` 只還原到空資料夾，還原後印出接回步驟並驗證資料庫可開啟；`tests/test_restore_drill.py` 完整演練：含筆記匯出 → 還原到空資料夾 → 驗證資料庫 → 用還原的資料庫開程式 → 比對筆記。
- **建議母版**：`--with db` 範本附加密備份匯出與還原指令，以及演練測試範本。
- **出處**：SPEC-032 R24、SPEC-033 R8、PROJECT_RULES「異地備份」。

### G7. 補強 `--stack gas --with web` 範本，並把 BART 遷移進母版結構

- **更正**：之前寫「母版只有 Python／Node 的專案類型」是錯的。母版已有 `--stack gas`（`src/project_template/packs/gas_pack.py`：`src/*.js` 用 Node 測試、打包成 `Code.gs`、專案內 clasp 部署、`.claspignore`、讀 `PropertiesService` 的設定、`doGet` 範例與測試用的假 `PropertiesService`），也可加 `--with web`，`migrate_project` 也支援 `gas` 附加。BART（`~/Downloads/BART/<BART 專案資料夾>`）只是當初沒有用母版開。
- **BART 需要、但母版 GAS 範本還沒有的**：
  1. `doPost` 接收範本：token 從指令碼屬性讀，**沒設定就拒絕所有寫入**（fail closed）；比對失敗回白話錯誤；支援 `ping` 測試連線。
  2. 寫入用 `LockService.getScriptLock().waitLock(30000)` 包住，`finally` 釋放（多台電腦同時上傳）。
  3. 批次去重：每批 `batch_id`，後端記在 `_batches` 分頁，重送回 `duplicate`（同 C8）。
  4. 固定部署 ID：用 `clasp deploy -i <部署 ID>` 更新同一個部署，`/exec` 網址才不變；部署 ID 放本機設定，不進 git。
  5. 前端（`--with web` 的靜態頁）：IndexedDB 離線佇列與自動重傳、設定頁「測試連線」、施測人員畫面鎖（E14 的 BART 參考，只防誤觸）、Wake Lock。
  6. 資料字典與版本：欄位說明（CSV＋Markdown＋試算表說明分頁）、改題目時遞增 `CODEBOOK_VERSION` 與 `APP_VERSION`。
  7. GitHub Pages 從 main 發布時，「合併到 main 就是對使用者上線」，AGENTS.md 加「合併 main 前先問」。
- **建議**：把上面 1～6 加進 `gas_pack.py` 與 `web_pack.py` 的「資料收集」選項；之後用 `migrate_project --stack gas --with web` 把 BART 收進母版結構（AGENTS.md、交接看板、ADR／ISSUE、CI 都會補上）。
- **出處**：`~/Downloads/BART/<BART 專案資料夾>`（`README.md`、`gas/Code.js`、`index.html`、git log v2.2～v2.7）；`01 project_template/src/project_template/packs/gas_pack.py`。
