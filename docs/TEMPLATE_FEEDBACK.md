# 給專案模板的改進建議 (TEMPLATE_FEEDBACK)

> 使用者說「以後每個專案都要這樣」的規則與個人習慣記在這裡（AGENTS.md 核心規則 11），由使用者決定是否更新專案模板（`~/Desktop/projects/01 project_template`）。只適用本專案的規則寫在 `docs/standards/PROJECT_RULES.md`。

## 怎麼讀這份文件

- **來源**：2026-12-14 全面盤點本專案（v0.2.0）後整理：`AGENTS.md`、`docs/standards/PROJECT_RULES.md`、28 份 ADR、102 份 ISSUE、43 份 SPEC、`scripts/` 的 19 支專案腳本、`.github/workflows/`、`tests/` 的結構與守衛、`.agents/` 框架被本專案改過的地方、本機對話摘要的「使用者習慣」段落，以及期末報告簡報（`DATA_DIR/final-submission/期末專題報告簡報.pdf`，82 頁）。
- **總表**只放一句話摘要，給母版的 `scripts/collect_feedback.py` 讀（它只讀表格列）。**每一條的完整說明在下方同編號的小節**：為什麼需要、本專案怎麼做（可以直接照抄的檔案）、建議母版放哪裡、怎麼驗收、出處。
- **已對照母版**（`01 project_template` commit `198555e`）：母版已有的 SO_REUSEADDR／TIME_WAIT 處理、`NoCacheStaticFiles`、Request-Scoped DB Session、`safe_resolve_under`、CSRF pack、`test_web_contracts`、`testing/sdd_bdd_tdd.md` 規範、`taste_design.md` 的 ASCII 原型關卡，不再重複提；有部分重疊的會寫明「母版目前有什麼、還缺什麼」。
- **和私人 repo 的關係**：本專案前身 `notebooklm-batch-studio`（私人、已封存）的 `docs/TEMPLATE_FEEDBACK.md` 還有 33 條「待決定」，母版的收集器也會讀到。下方標了「延續私人 repo」的條目是同一件事的完整展開版；母版處理時以本檔為準，處理完可一併把私人 repo 那幾列改成相同狀態。
- **狀態**只用：`待決定`（新建議）、`已採用`（母版已更新）、`不採用`。
- **編號**：A 使用者要求與協作習慣、B 流程與框架工具、C 架構與後端、D 網頁前端、E 資安、F 測試與 CI、G 安裝、更新與維運。

## 總表

| 日期 | 建議 | 來源（對話 / 任務） | 狀態 |
|---|---|---|---|
| 2026-12-14 | **A1【使用者要求】測試與設定一律串成 CLI 指令**：能用指令做的就不手動設定（例：Open WebUI 接 MCP 也用指令），AI 能直接執行、結果可重現（詳見 A1） | gemini-notebook-study-studio / 使用者要求（簡報 p.38 ③） | 待決定 |
| 2026-12-14 | **A2【使用者要求】動工前的多角色實作計畫**：寫 implementation plan 時先讓 11 個專業角色各自提要求與驗收條件，合併進規格後才動工（詳見 A2） | gemini-notebook-study-studio / 使用者要求（簡報 p.38 ①）、SPEC-031 | 待決定 |
| 2026-12-14 | **A3【使用者要求】介面先畫再做：PPT 線框圖＋多版可點擊 HTML 原型**：使用者用 PPT 畫線框圖當驗收對照圖；Agent 先做 3～5 版 HTML 原型並排比較，選定後才改正式程式（詳見 A3） | gemini-notebook-study-studio / 使用者要求（簡報 p.38 ②、p.22）、ADR-007、`docs/design/` | 待決定 |
| 2026-12-14 | **A4【使用者要求】可依需要開啟的專業測試**：CRUD、壓力／負載（Locust、k6）、資安掃描（Bandit、Semgrep、OWASP ZAP）、無障礙與視覺回歸（axe、Playwright 截圖比對）（詳見 A4） | gemini-notebook-study-studio / 使用者要求（簡報 p.38 ④） | 待決定 |
| 2026-12-14 | **A5【協作】和 AI 對話的固定方法**：先讓 AI 追問需求、先出圖不改程式、截圖上圈問題、請 AI 換角色批判、一個 AI 寫計畫另一個做、AI 的報告交給另一個 AI 逐條核對、對話太長就交接換新對話（詳見 A5） | gemini-notebook-study-studio / 簡報 p.21–22、2026-12-08 對話摘要 | 待決定 |
| 2026-12-14 | **A6【協作】UI 檢查固定做法**：桌面／平板／手機三種尺寸 × 日光／暗夜兩種模式都看，先給截圖與問題清單、確認後才動手（詳見 A6） | gemini-notebook-study-studio / 2026-12-14 對話摘要；延續私人 repo 2026-11-15 | 待決定 |
| 2026-12-14 | **A7【協作】自動化優先、零手動、網頁路徑一律用選的**：使用者不手打路徑、不複製貼上；能在網頁點選或背景自動完成的就自動完成（詳見 A7） | gemini-notebook-study-studio / PROJECT_RULES（2026-11-25 定案）、ISSUE-077～079 | 待決定 |
| 2026-12-14 | **A8【協作】報告與簡報的寫法**：就事論事、專業名詞附英文全名與白話解釋、真實資料去識別化、別人的圖只用開放授權並標註（詳見 A8） | gemini-notebook-study-studio / 2026-12-14 對話摘要 | 待決定 |
| 2026-12-14 | **A9【協作】推送與收工的口語約定**：說「推上去」才推送、「收工」代表同意更新文件並推送；多個 Agent 共用資料夾時，收工只提交自己的檔案並等對方做完（詳見 A9） | gemini-notebook-study-studio / 2026-12-08 摘要、私人 repo 對話摘要 | 待決定 |
| 2026-12-14 | **A10【協作】整合或退役舊專案時的完整移植清單**：不只搬功能程式，測試、fixtures、規格、ISSUE、ADR、程序鎖等配套一起搬（詳見 A10） | gemini-notebook-study-studio / ISSUE-052、053、054→057、ADR-011、ADR-012 §5 | 待決定 |
| 2026-12-14 | **A11【協作】新舊專案完全分開**：新專案用新的 DATA_DIR、登入資料夾、埠號與預設名稱，舊專案只留作紀錄（詳見 A11） | gemini-notebook-study-studio / ISSUE-098、SPEC-036 R5、私人 repo 對話摘要 | 待決定 |
| 2026-12-14 | **A12【流程】依專案規模分級套用**：週末小腳本／會用幾個月／要給別人用，三級各自要做到哪裡；`new_project` 加 `--tier`（詳見 A12） | gemini-notebook-study-studio / 簡報 p.39 | 待決定 |
| 2026-12-14 | **B1【流程】SDD→BDD→TDD 的追蹤工具 `spec_trace.py`**：測試標註 `@spec SPEC-NNN Sx`，沒有測試的驗收情境會被 CI 擋下；舊規格至少被一個測試引用；被取代的情境標 `[Superseded by ADR-NNN]`（詳見 B1） | gemini-notebook-study-studio / SPEC-031 R9、SPEC-032 R28、SPEC-037 R2；延續私人 repo 2026-12-02 | 待決定 |
| 2026-12-14 | **B2【流程】規格範本補強**：必寫「不做什麼」、需求 R 與驗收 S 都編號、規格狀態要和實際一致（詳見 B2） | gemini-notebook-study-studio / 簡報附錄 C-4、SPEC-032 R28–R29 | 待決定 |
| 2026-12-14 | **B3【流程】ISSUE 範本把「防回歸」設為必填**：寫出測試檔名、根本原因寫到程式層級、程式碼註解加 `Refs: ISSUE-NNN`、外部根因只能標「已規避」（詳見 B3） | gemini-notebook-study-studio / 簡報附錄 B-5、C-6、C-7 | 待決定 |
| 2026-12-14 | **B4【流程】動工前 Spike、動手時 Dry-run、只封存不刪除**（詳見 B4） | gemini-notebook-study-studio / 簡報 p.26、ADR-015、SPEC-016 | 待決定 |
| 2026-12-14 | **B5【流程】多個 AI 同時開工的規則**：同一時間只有一個 AI 寫程式；要平行就用 git worktree；提交只提交自己改的路徑（詳見 B5） | gemini-notebook-study-studio / 簡報附錄 B-6、2026-12-08 對話摘要 | 待決定 |
| 2026-12-14 | **B6【框架】任務卡加 `deferred`（使用者暫停）與 `waiting_user`（等使用者驗收）**：本專案已改好 `.agents/bin/agent_task.py` 與 `finish.py`，可直接併回母版（詳見 B6） | gemini-notebook-study-studio / SPEC-033 R4、ADR-023；延續私人 repo 2026-12-02 | 待決定 |
| 2026-12-14 | **B7【框架】`finish --tag` 發版時同步更新 `uv.lock` 的版本**：否則 CI 的 `uv sync --locked` 在發版 commit 失敗；本專案 `finish.py` 已改好（詳見 B7） | gemini-notebook-study-studio / `tests/test_release_gate.py`（v0.1.1 CI 失敗） | 待決定 |
| 2026-12-14 | **B8【框架】測試指令一律 `discover -s tests -t . -b`**：`-t .` 讓測試隔離守衛先載入，`-b` 讓測試輸出只在失敗時顯示；`compliance-scanner`、`tdd-bugfix` 已在本專案改好（詳見 B8） | gemini-notebook-study-studio / ADR-024、SPEC-030 R10 | 待決定 |
| 2026-12-14 | **B9【框架】任務卡狀態只能經 `agentctl` 改，`check` 比對卡片與交接看板**（詳見 B9） | gemini-notebook-study-studio / 延續私人 repo 2026-11-30 | 待決定 |
| 2026-12-14 | **B10【流程】`docs/ROADMAP.md` 的「待你測試」清單**：Agent 能自己驗證的就驗證；需要使用者本人（帳號、手機、額度、外部 App）的寫成有步驟與達標條件的清單（詳見 B10） | gemini-notebook-study-studio / PROJECT_RULES、`docs/ROADMAP.md`；延續私人 repo 2026-11-30 | 待決定 |
| 2026-12-14 | **B11【流程】功能盤點由程式產生、本機使用統計、發版前功能檢討**：`feature_inventory.py`、`usage_review.py`、去留規則（詳見 B11） | gemini-notebook-study-studio / SPEC-031 R22、R29、SPEC-032 R27、SPEC-033 R12 | 待決定 |
| 2026-12-14 | **B12【文件】`docs/architecture/GLOSSARY.md` 術語對照表**（詳見 B12） | gemini-notebook-study-studio / SPEC-031 R27 | 待決定 |
| 2026-12-14 | **B13【流程】發版與 GitHub Release**：`release_tag.py` 取最新標籤與該版 CHANGELOG，`gh release create`，`update.sh` 預設更新到最新標籤（詳見 B13） | gemini-notebook-study-studio / SPEC-034 R4、ADR-024、ADR-027 | 待決定 |
| 2026-12-14 | **B14【框架】把 `design-psychology-master` skill 收進母版**：本專案獨有，母版沒有（詳見 B14） | gemini-notebook-study-studio / `.agents/skills/design-psychology-master/` | 待決定 |
| 2026-12-14 | **B15【框架】code-review-guard 的「刪除註解」誤判**：CSS 的 `#id`、Markdown 的 `#` 標題被當註解；拆檔搬移的註解也被算刪除（詳見 B15） | gemini-notebook-study-studio / 延續私人 repo 2026-11-25、2026-12-01 | 待決定 |
| 2026-12-14 | **C1【架構】只有 config 讀設定、`AppConfig` 集中所有 DATA_DIR 子路徑**：其他層禁止呼叫 `load_config()`，有測試擋（詳見 C1） | gemini-notebook-study-studio / ISSUE-063、ADR-014 | 待決定 |
| 2026-12-14 | **C2【架構】單一組裝點 `entrypoints/composition.py`**：`build_core_services(cfg, engine, **overrides)` 給 HTTP、MCP、網頁共用，測試用 overrides 換假服務（詳見 C2） | gemini-notebook-study-studio / ADR-022、SPEC-032 R21 | 待決定 |
| 2026-12-14 | **C3【架構】錯誤類型決定狀態碼、統一錯誤格式**：`InvalidInputError`／`NotFoundError`／`ConflictError`，回應 `{"detail","code","hint"}`，422 用 `jsonable_encoder`，500 不洩漏內部訊息（詳見 C3） | gemini-notebook-study-studio / ADR-022、SPEC-031 R10、SPEC-032 R2、R7、ISSUE-084 | 待決定 |
| 2026-12-14 | **C4【架構】技術債只減不增＋檔案 450 行就拆**：Mixin、`except Exception`、未型別提示各有上限，只能往下調（詳見 C4） | gemini-notebook-study-studio / SPEC-030 R8、SPEC-033 R10、SPEC-037；延續私人 repo 2026-12-01 | 待決定 |
| 2026-12-14 | **C5【架構】單一背景排程器**：週期工作都註冊到 `BackgroundScheduler`，長週期工作的上次執行時間存檔，重啟不會提早重跑（詳見 C5） | gemini-notebook-study-studio / ADR-021、SPEC-031 R25 | 待決定 |
| 2026-12-14 | **C6【架構】背景工作佇列範本**：規劃與執行分開、啟動時救回卡住的工作、狀態只存資料庫、品質不合格進 `needs_review`、額度不足進等待、冷卻與重試上限（詳見 C6） | gemini-notebook-study-studio / ISSUE-002、035、038、ADR-005；延續私人 repo 2026-11-22 | 待決定 |
| 2026-12-14 | **C7【架構】串接外部服務與非官方 SDK 的守則**：版本鎖定與升級清單、只用公開介面、回傳狀態也要檢查失敗、用回傳的 id 精準操作、不信任預設值（詳見 C7） | gemini-notebook-study-studio / ADR-004、ADR-020、ISSUE-003～005、016、070 | 待決定 |
| 2026-12-14 | **C8【架構】冪等鍵中介層 `Idempotency-Key`**：結果存資料庫、綁定請求內容雜湊、同鍵不同內容回 422（詳見 C8） | gemini-notebook-study-studio / SPEC-031 R11、SPEC-032 R6、ADR-022 | 待決定 |
| 2026-12-14 | **C9【架構】SQLite 連線與維護預設值**：WAL、`busy_timeout`、外鍵、依網址共用 engine、`UTCDateTime`、每週完整性檢查與備份、備份只留 8 份（詳見 C9） | gemini-notebook-study-studio / SPEC-031 R5、R13、SPEC-032 R22–R23、SPEC-036 R9、ADR-023；延續私人 repo 2026-12-02 | 待決定 |
| 2026-12-14 | **C10【架構】資料庫還原與遷移的安全做法**：還原只用 SQLite backup API（`db-restore`）、回復演練腳本、遷移檢查只在暫存資料庫與複本上跑（詳見 C10） | gemini-notebook-study-studio / ISSUE-095、ADR-024、SPEC-032 R4、SPEC-034 R6 | 待決定 |
| 2026-12-14 | **C11【架構】寫檔三件套：原子寫入＋跨程序檔案鎖＋工作程序鎖 `RunLock`**（詳見 C11） | gemini-notebook-study-studio / ISSUE-054、057、075 | 待決定 |
| 2026-12-14 | **C12【架構】完整資料匯出／匯入**：manifest＋SHA-256、只匯入新安裝、匯入後遷移並改寫路徑前綴、壓縮檔先驗證再解開（詳見 C12） | gemini-notebook-study-studio / ADR-026、SPEC-036、ISSUE-100；延續私人 repo 2026-12-02 | 待決定 |
| 2026-12-14 | **C13【架構】網頁偏好存在伺服器資料庫**：localStorage 只當首屏快取；伺服器回應前不送變更，避免舊快取蓋掉紀錄（詳見 C13） | gemini-notebook-study-studio / ADR-009、ISSUE-033 | 待決定 |
| 2026-12-14 | **C14【架構】MCP 與 OpenAPI 細節**：`confirm` 的統一回傳、精簡工具組、給 Open WebUI 的精簡 OpenAPI、HEAD 另外註冊避免 operationId 重複（詳見 C14） | gemini-notebook-study-studio / ADR-013、SPEC-031 R12、SPEC-032 R20、ISSUE-048、087 | 待決定 |
| 2026-12-14 | **C15【架構】時間規則：資料庫存 UTC、給人看的日期用本機時區**（詳見 C15） | gemini-notebook-study-studio / ADR-022、ISSUE-090 | 待決定 |
| 2026-12-14 | **C16【架構】log 規則補強**：每個 except 都記 log、禁止 `except: pass`、uvicorn 存取 log 遮蔽 token（詳見 C16） | gemini-notebook-study-studio / ISSUE-085、093 | 待決定 |
| 2026-12-14 | **D1【前端】嚴格 CSP `script-src 'self'`**：不寫 inline 事件與 script，改用 `data-on-*` 由受限文法分派（詳見 D1） | gemini-notebook-study-studio / ADR-019、SPEC-030、ISSUE-080；延續私人 repo 2026-12-01 | 待決定 |
| 2026-12-14 | **D2【前端】嚴格 CSP `style-src 'self'`**：不寫 `style=` 與 `<style>`，改用 class、`data-style` 與 constructed stylesheet（詳見 D2） | gemini-notebook-study-studio / ADR-021、SPEC-031 R18；延續私人 repo 2026-12-02 | 待決定 |
| 2026-12-14 | **D3【前端】禁用 `prompt/confirm/alert`，改用頁內對話框**：在 App 內建瀏覽器會失效；對話框限制高度、內容可捲動（詳見 D3） | gemini-notebook-study-studio / ISSUE-074、076；延續私人 repo 2026-11-30 | 待決定 |
| 2026-12-14 | **D4【前端】不可信內容的顯示工具組**：`escHtml`（含引號）、`jsAttr`、`safeHttpUrl`、Markdown 連結白名單；AI 產生的整頁 HTML 放沙箱 iframe（詳見 D4） | gemini-notebook-study-studio / ADR-013、016、ISSUE-046 | 待決定 |
| 2026-12-14 | **D5【前端】無建置的型別與契約工具鏈**：`// @ts-check`＋`jsconfig.json`、跨檔全域名稱檢查、從 OpenAPI 產生 `api.d.ts`、`node --test`（詳見 D5） | gemini-notebook-study-studio / SPEC-031 R16–R17、SPEC-032 R13、SPEC-037 R5、ISSUE-086；延續私人 repo 2026-12-02 | 待決定 |
| 2026-12-14 | **D6【前端】載入效能**：script 由伺服器合併成帶版本的 bundle、帶 `?v=` 的檔長期快取、選擇性 gzip、大型函式庫用到才載入、最小化（詳見 D6） | gemini-notebook-study-studio / ADR-023、SPEC-032 R12、ISSUE-099 | 待決定 |
| 2026-12-14 | **D7【前端】共用狀態元件、`apiFetch`、第一次使用與未登入畫面**（詳見 D7） | gemini-notebook-study-studio / SPEC-031 R14、SPEC-035 R3–R4、ISSUE-024、097；延續私人 repo 2026-11-22 | 待決定 |
| 2026-12-14 | **D8【前端】無障礙基本要求**：每個欄位有標籤、焦點框、對比 ≥ 4.5:1、觸控區 ≥ 44px、狀態不只靠顏色（詳見 D8） | gemini-notebook-study-studio / SPEC-031 R15、SPEC-032 R14–R16、SPEC-036 R7 | 待決定 |
| 2026-12-14 | **D9【前端】RWD 與瀏覽器的坑**：雙軌選擇器、Safari `vh`、`overflow-x: clip`、`scrollbar-gutter`、View Transitions、macOS 隱私詢問（詳見 D9） | gemini-notebook-study-studio / ISSUE-026、029、031、032、079 | 待決定 |
| 2026-12-14 | **D10【前端】PWA、離線與手機**：網路優先、快取上限、寫入與登入不快取、撤銷就清快取、iOS 離線需要 HTTPS、Media Session（詳見 D10） | gemini-notebook-study-studio / SPEC-031 R19、R26、SPEC-032 R18–R19、SPEC-033 R13 | 待決定 |
| 2026-12-14 | **D11【前端】檔案與資料夾選擇器範本**：允許的根目錄、起始畫面不讀受保護資料夾、讀取中與逾時（詳見 D11） | gemini-notebook-study-studio / ISSUE-077～079、091 | 待決定 |
| 2026-12-14 | **D12【前端】版面參考線複製完整路徑、版面拖拉微調模式**（詳見 D12） | gemini-notebook-study-studio / 延續私人 repo 2026-11-15 | 待決定 |
| 2026-12-14 | **D13【前端】平板、觸控與 Apple Pencil**（詳見 D13） | gemini-notebook-study-studio / 延續私人 repo 2026-11-15 | 待決定 |
| 2026-12-14 | **D14【前端】連本機周邊服務（WebSocket 等）預設關閉，端到端測試要在沒開周邊服務時也跑**（詳見 D14） | gemini-notebook-study-studio / ISSUE-102、ADR-028 | 待決定 |
| 2026-12-14 | **D15【前端】靜態 Demo 版與 GitHub Pages**：用真實前端＋假資料產生單檔示範頁，CI 部署並自動重試（詳見 D15） | gemini-notebook-study-studio / SPEC-035 R8、`scripts/build_demo.py`；延續私人 repo 2026-11-22 | 待決定 |
| 2026-12-14 | **E1【資安】請求防護中介層**：跨站請求擋 403、JSON 2 MB 與上傳 100 MB 上限回 413（詳見 E1） | gemini-notebook-study-studio / ADR-022、ISSUE-083；延續私人 repo 2026-12-02 | 待決定 |
| 2026-12-14 | **E2【資安】Host 檢查與遠端存取**：空 Host 回 400；遠端用 token 換每台裝置的 session，可個別撤銷、30 天失效、猜錯 10 次回 429，附登入頁（詳見 E2） | gemini-notebook-study-studio / ADR-021、023、SPEC-039、ISSUE-049 | 待決定 |
| 2026-12-14 | **E3【資安】私人檔案權限**：伺服器啟動時把 `.env`、資料庫、登入資料夾收緊為 600／700（詳見 E3） | gemini-notebook-study-studio / ISSUE-101、SPEC-035 R5 | 待決定 |
| 2026-12-14 | **E4【資安】路徑安全工具**：`validate_path_segment`、`ensure_within_roots`、用 `is_relative_to` 不用 `startswith`（詳見 E4） | gemini-notebook-study-studio / ADR-013、ISSUE-010、045、047、049 | 待決定 |
| 2026-12-14 | **E5【資安】帳號登入**：程式不輸入、不保存密碼；需要登入的網站用獨立資料夾的真 Chrome＋CDP，登入狀態驗證後才取代舊檔（詳見 E5） | gemini-notebook-study-studio / ADR-001、002、017、ISSUE-043、053 | 待決定 |
| 2026-12-14 | **E6【資安】提示注入的威脅模型**：AI 讀到的內容和 AI 的產出都當成陌生人寫的資料；會改資料的 MCP 工具一律要 `confirm`（詳見 E6） | gemini-notebook-study-studio / ADR-013、ISSUE-046、048、簡報 p.24 | 待決定 |
| 2026-12-14 | **E7【資安】供應鏈**：`pip-audit`、`pnpm audit`、Actions 用 SHA 鎖版、workflow 權限 `contents: read`、Dependabot 忽略大版本、授權檢查（禁用 AGPL）（詳見 E7） | gemini-notebook-study-studio / ISSUE-082、089、SPEC-034 R3、簡報 p.25 | 待決定 |
| 2026-12-14 | **E8【資安】OWASP Top 10:2025 對照表**：每個專案逐條填做法與 ISSUE 編號，多角色審核的資安角色以它為清單（詳見 E8） | gemini-notebook-study-studio / 簡報附錄 C-21～C-26 | 待決定 |
| 2026-12-14 | **E9【規範】Twelve-Factor 對照表**：每個專案填「照做／調整／不適用」與理由（詳見 E9） | gemini-notebook-study-studio / 簡報附錄 C-20 | 待決定 |
| 2026-12-14 | **E10【資安】`SECURITY.md` 範本**（詳見 E10） | gemini-notebook-study-studio / SPEC-036 R13 | 待決定 |
| 2026-12-14 | **E11【資安】「開工第一天」資安清單**：建立專案時就做好，不要事後補；含「帳密不要貼進 AI 對話」（詳見 E11） | gemini-notebook-study-studio / 簡報 p.25 | 待決定 |
| 2026-12-14 | **E12【資安】公開 repo 衛生**：範例與測試去識別化、發布前掃描個資、公開版預設資料夾名稱不同、Agent 入口檔不進 git（詳見 E12） | gemini-notebook-study-studio / ISSUE-096、098、ADR-025、027、SPEC-035；延續私人 repo 2026-12-02 | 待決定 |
| 2026-12-14 | **F1【測試】測試隔離守衛 `tests/__init__.py`**：資料與登入資料夾指向暫存、不讀 `.env`、擋掉非本機連線（詳見 F1） | gemini-notebook-study-studio / ISSUE-015、094、ADR-024、SPEC-034 R1–R2；延續私人 repo 2026-12-02 | 待決定 |
| 2026-12-14 | **F2【CI】完整 CI 範本**：檢查 job 與 e2e job 平行，含型別檢查、漏洞掃描、覆蓋率、規格追蹤、產生檔過期檢查、遷移檢查（詳見 F2） | gemini-notebook-study-studio / `.github/workflows/ci.yml`、SPEC-031、032、037 R3；延續私人 repo 2026-12-02 | 待決定 |
| 2026-12-14 | **F3【CI】`scripts/ci_status.py --wait`：推送後一定看 CI**（只看目前分支、等 HEAD 的結果）（詳見 F3） | gemini-notebook-study-studio / ISSUE-081、088、簡報附錄 B-7；延續私人 repo 2026-12-02 | 待決定 |
| 2026-12-14 | **F4【測試】覆蓋率總門檻＋個別模組下限 `coverage_floors.py`**（詳見 F4） | gemini-notebook-study-studio / SPEC-032、SPEC-033 R6 | 待決定 |
| 2026-12-14 | **F5【測試】瀏覽器端到端測試範本**：隔離伺服器、CSP 違規 0、主控台錯誤 0、鍵盤與對比檢查、WebKit、第一次使用流程（詳見 F5） | gemini-notebook-study-studio / `tests/e2e/`、SPEC-031 R6、SPEC-035 R3、SPEC-036 R11、ISSUE-097、102 | 待決定 |
| 2026-12-14 | **F6【測試】隔離的手動驗收伺服器 `isolated_server.py`**：暫存資料、假的外部服務、獨立埠號，讓 Agent 和使用者點真的介面也不碰真資料（詳見 F6） | gemini-notebook-study-studio / PROJECT_RULES（實機驗收）；延續私人 repo 2026-11-30 | 待決定 |
| 2026-12-14 | **F7【測試】快速測試組 `test_fast.py`**：開發中常跑（本專案 46 秒），完整測試留給提交前與 CI（詳見 F7） | gemini-notebook-study-studio / 2026-12-08 對話摘要、簡報 p.26 | 待決定 |
| 2026-12-14 | **F8【測試】README 的數字與程式一致**：頁數、工具數等由測試比對（詳見 F8） | gemini-notebook-study-studio / SPEC-035 R6 | 待決定 |
| 2026-12-14 | **F9【測試】外部服務的假物件與契約測試**：一個離線 `DummyClient`＋fixtures；換實作時用契約測試確認介面一致（詳見 F9） | gemini-notebook-study-studio / `tests/dummy_client.py`、`test_gemini_web_driver_contract.py` | 待決定 |
| 2026-12-14 | **G1【安裝】`install.sh` 與 `update.sh`**：可重跑、不覆蓋設定；更新先停伺服器、備份、依版本標籤更新、遷移（詳見 G1） | gemini-notebook-study-studio / 核心規則 14、SPEC-034 R4、ADR-024 | 待決定 |
| 2026-12-14 | **G2【安裝】macOS 一鍵開啟的 App 與開機自動啟動**（詳見 G2） | gemini-notebook-study-studio / `scripts/build_mac_app.sh`、`launch_app.sh`、`autostart.py`；延續私人 repo 2026-11-01 | 待決定 |
| 2026-12-14 | **G3【維運】埠號管理**：全機 `PORTS.md` 總表、正式／開發／隔離測試各用一個埠、被占用時列出是哪個程式（詳見 G3） | gemini-notebook-study-studio / PROJECT_RULES §2 | 待決定 |
| 2026-12-14 | **G4【安裝】自動產生 Agent 工具設定檔**：`.claude/launch.json`、`.vscode/mcp.json`（詳見 G4） | gemini-notebook-study-studio / `.claude/launch.json`、`.vscode/mcp.json` | 待決定 |
| 2026-12-14 | **G5【維運】資料保留政策**：`deleted/` 列出超過 90 天、匯出超過 30 天移走、備份只留 8 份、磁碟用量卡片（詳見 G5） | gemini-notebook-study-studio / SPEC-031 R23、SPEC-032 R23、R25、ISSUE-101 | 待決定 |
| 2026-12-14 | **G6【維運】加密的異地備份**：`backup-export` 產生需要密碼的備份檔，不能寫到 iCloud 路徑，只還原到空資料夾（詳見 G6） | gemini-notebook-study-studio / SPEC-032 R24、SPEC-033 R8 | 待決定 |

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
  8. **看到奇怪的修法要追問根因**：例如 AI 用填色蓋住 Safari 側欄空隙（ISSUE-031），使用者要求「不要用填充來蒙混過關」。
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
- **本專案 ROADMAP 的結構**（可當範本）：1. 發版門檻、2. 暫停中的功能（使用者決定）、3. 待你測試、4. 要持續觀察的已知問題（根因在外部）、5. 技術債（只減不增）。
- **建議母版**：新專案附 `docs/ROADMAP.md` 範本（上面 5 節）；`session-closeout` 收工時更新第 3 節；配合 B6 的 `waiting_user` 狀態。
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
- **建議母版**：依副檔名判斷註解語法（CSS 只認 `/* */`、Markdown 不檢查）；計算時扣掉在同一個 diff 中被原樣加回的註解行。
- **出處**：私人 repo `docs/TEMPLATE_FEEDBACK.md` 2026-11-25、2026-12-01 列。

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

## D. 網頁前端

### D1. 嚴格 CSP `script-src 'self'`：用 `data-on-*` 取代 inline 事件

- **為什麼**：AI 產出的內容可能夾帶程式（提示注入，E6）。只要頁面允許 `'unsafe-inline'`，跳脫漏一處就會被執行；拿掉後，即使漏了瀏覽器也不會執行（第二道防線）。ISSUE-080 也顯示 inline `onclick='f(${JSON.stringify(x)})'` 在資料含單引號時會壞掉，甚至讓資料變成程式碼。
- **本專案的做法**（ADR-019、SPEC-030）：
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

- **真實案例（ISSUE-076）**：Claude 桌面 App 的內建瀏覽器對 `prompt()` 直接拋錯、`confirm()` 一律回傳取消、`alert()` 不顯示，按鈕「按了沒反應」；平常用 Chrome 都正常，所以一直沒發現。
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
- **母版目前**：`pointer: coarse` ≥ 44 px 已納入 v3.6.0；Apple Pencil 仍待決定。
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

### E8. OWASP Top 10:2025 對照表

- **為什麼**：OWASP Top 10 是十大風險「類別」，不是十條規則。逐條對照能看出哪一類還沒處理，也讓多角色審核的資安角色有固定清單（A2）。
- **本專案的對照**（可當範例，母版範本留空讓每個專案填）：
  | 類別 | 本專案的對應 |
  |---|---|
  | A01 存取控制失效 | 只聽 127.0.0.1；遠端要登入、可逐台撤銷；路徑檢查；MCP 要確認 |
  | A02 安全設定錯誤 | CSP 等安全標頭；檢查 Host 標頭（ISSUE-049） |
  | A03 軟體供應鏈失效 | 鎖定版本檔；CI 跑套件漏洞掃描（ISSUE-082） |
  | A04 加密失效 | 手機經 Tailscale HTTPS；不存主要帳號密碼；憑證權限 600 |
  | A05 注入攻擊 | AI 產出的提示注入 XSS（ISSUE-046）；CSP；資料庫用參數化查詢 |
  | A06 不安全的設計 | 規格寫「不做什麼」；8 輪多角色審核 |
  | A07 身分驗證失效 | 錯 10 次鎖 10 分鐘（429）；token 不進 log（ISSUE-085） |
  | A08 軟體或資料完整性失效 | 原子寫入；冪等鍵；匯入壓縮檔防炸彈（ISSUE-100） |
  | A09 日誌與警示失效 | 每個模組都有 logger、run id；但 CI 紅燈曾沒人看（附錄 B-7） |
  | A10 例外狀況處理不當 | 錯誤類型對應狀態碼（ADR-022）；籠統錯誤處理只減不增 |
- **附各類的標準防法頁**：CSP（D1）、CSRF（E1）、路徑穿越（E4）、冪等鍵（C8）、最小權限（E3、E6）。
- **建議母版**：新增 `docs/standards/security/owasp_top10.md`：每類的意思、常見做法、本範本已內建的防線；新專案的 `docs/architecture/ARCHITECTURE.md` 附空白對照表，`compliance-scanner` 檢查有沒有填。
- **出處**：簡報附錄 C-21～C-26。

### E9. Twelve-Factor 對照表

- **為什麼**：Twelve-Factor 是 2011 年 Heroku 為「雲端、多人用」的服務寫的；本機個人工具不一定全部適用，但逐條判斷能確認重要的幾條（特別是第 III 條：設定放環境變數）沒漏。
- **本專案的對照**（6 照做、5 調整、1 不適用）：I 程式碼庫（照做：一個 git repo）、II 依賴（照做：uv.lock／pnpm-lock，禁止全域安裝）、III 設定（照做：`.env`，只有 config 層讀）、IV 外部服務（照做：資料庫、Ollama 都用網址設定可換）、V 建置發布執行（調整：沒有建置步驟，發布用版本標籤）、VI 程序（調整：狀態在資料庫與 DATA_DIR，部分 JSON 要加鎖）、VII 綁定埠（照做：127.0.0.1:8768）、VIII 並行（不適用：一個人用）、IX 可隨時丟棄（調整：啟動時救回卡住的工作）、X 開發與正式一致（調整：同一台 Mac，示範版是靜態頁）、XI 日誌（調整：寫到 `DATA_DIR/logs`，用 run id 串起一次執行）、XII 管理工作（照做：一次性指令 agentctl、db-restore、init-data）。
- **建議母版**：新增 `docs/standards/architecture/twelve_factor.md`（每條原意＋本範本預設怎麼做），新專案在 `ARCHITECTURE.md` 填「照做／調整／不適用」與理由。
- **出處**：簡報附錄 C-20。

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
- **建議母版**：`new_project` 問「這個 repo 會公開嗎？」，會公開就預設上面的 `.gitignore`、`test_public_repo_hygiene.py`（禁用字樣清單放 `.env` 或私人設定）、LICENSE、`SECURITY.md`；需要私人開發＋公開發布的專案再提供 `publish_public.py` 範本。
- **出處**：ISSUE-096、098、101、ADR-025、027、SPEC-035 R1–R2、R7、R9；延續私人 repo 2026-12-02。

## F. 測試與 CI

### F1. 測試隔離守衛 `tests/__init__.py`

- **真實案例**：CLI 測試直接讀寫真實資料庫（ISSUE-015）；斷網跑測試時，有一個測試嘗試連線 Google 12 次，檢查後發現 79 個測試檔有 55 個指向使用者真實的登入資料夾（ISSUE-094）。原因是設定的預設值寫死真實資料夾，測試大多沒另外指定；CI 上沒有這個資料夾，所以 CI 從沒發現。測試在本機「能過」不代表安全——可能正用著真帳號與額度。
- **做法**（`tests/__init__.py`，約 80 行，可直接當範本）：
  1. 建立暫存資料夾（結束時刪除），把 `DATA_DIR`、登入資料夾（本專案是 `NOTEBOOKLM_HOME`）指向它，並設 `NBS_TESTING=1`。
  2. 讓 `load_config()` 不讀專案 `.env`（否則 `.env` 的 DATA_DIR 會勝出）。
  3. 改寫 `socket.socket.connect`：只允許 127.0.0.1／::1／localhost，其他一律拋錯並提示「用 fake」；設 `NBS_ALLOW_NETWORK=1` 才放行（只給刻意的手動檢查，不准進 CI）。
  4. 測試指令必須 `discover -s tests -t .`（B8），守衛才會先載入。
  5. 設定類別的預設路徑改成建立時讀環境變數（C1），守衛才換得掉。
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
