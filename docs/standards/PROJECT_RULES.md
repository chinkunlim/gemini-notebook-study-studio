# 本專案專屬規則 (PROJECT_RULES)

> 規則分兩層：`docs/standards/` 的其他文件是**所有專案通用**的規範（由專案模板提供，`agentctl update` 會更新）；
> 本檔是**只適用這個專案**的規則，由這個專案自己維護，模板更新時不會被覆蓋。每次開工都要讀。

## 1. 領域知識與術語

- **課程**：`DATA_DIR/study/<學期>/<課程資料夾>`（例 `115-1/CP__90000-細胞生理學`）對應一門課與一本 Gemini Notebook；課程代碼為 `<學期>_<課號>`（例 `115-1_CP90000`），筆記本標題為 `[<課號>] <課名> (<學期>)`。
- **分類與講次**：標準五分類為 `01 Materials`（課本與文獻）、`02 Handouts`（老師教材）、`03 Notes`（AI 筆記與個人隨筆）、`04 Homework`（作業）、`05 Assignments`（報告），可用 `.env` 的 `STUDY_CATEGORIES` 自訂；讀取相容 `01 Material`/`02 Handout` 別名。**講次來源**：`02 Handouts`（含子資料夾）內的 PDF 為講次；`02 Handouts` 沒有 PDF 時，改用 `01 Materials/<課本名>/` 中有 `.textbook.json` 標記的課本章節（SPEC-018），講次編號取自檔名 `ChNN`／`NN_`；`01 Materials` 預設不上傳（僅勾選「課本作為整門課來源」時納入）。
- **未歸檔區 (`scratch/`)**：`DATA_DIR/scratch/<種類>/`（`literature`、`notes`、`outputs`、`uploads`、`unarchived`）集中存放未歸檔或撤銷歸檔的檔案。
- **產出**：audio (`.m4a`)、quiz（×3：1 基礎、2 理解、3 模擬考，各 30 題）、infographic、mind map、flashcards、study guide、concept explanation report、學習網頁（`learning_site.html`，經 Gemini Notebook 對話產生，SPEC-021）；整門課另有模擬考、全課程 mind map 與整本書學習網頁（`course_learning_site.html`）。學習網頁只經沙箱路由 `/api/artifacts/{code}/site/…` 開啟（ADR-016）。
- **產出組合（profile）**：`full`、`quiz-only`、`exam-prep`（見 SPEC-001）以及不排程生成的 `record-only`（過去學期只登錄建立學習紀錄；可透過 SPEC-015 `adopt_existing_outputs` 將既有的 `03 Notes/NotebookLM/` 檔納管為 `done` 工作，且禁止對無筆記本的 `record-only` 課程觸發 `regenerate`，ISSUE-068）。可於 Web 介面自由切換個別項目開關。
- **版本化重新生成**：重新生成時不覆蓋舊檔案，Gemini Notebook 遠端標題後綴 `(v2)`，本機檔名後綴 `_v2`（歷史紀錄於 `job_versions`）。
- **多裝置資訊圖表**：資訊圖表預設為直式，並由 `image_fitter` 同步輸出 A4 PDF、iPad Air 4 (2360x1640) 與 MacBook Pro 14 吋 (3024x1964) 規格。
- **學生研讀工作台 (Study Portal)**：整合線上互動測驗、作答記錄 (`quiz_attempts`)、錯題本 (`quiz_mistakes`)、3D 閃卡、語音播放與 Anki CSV 間隔重複匯出。
- **研讀計畫與間隔複習 (SPEC-007)**：每日「Today」學習任務排程、考前倒數天數動態調整、跨講混合複習、測驗題目之 Gemini Notebook AI 詳解快取 (`explanations`)。
- **學習心理學與智慧閱讀 (SPEC-008)**：講義 PDF.js 離線閱讀器、Gemini Notebook 核心重點萃取與引文畫線定位、艾賓浩斯半衰期記憶強度計算（連續天數與掌握度熱圖）、作答信心評分（sure-but-wrong 認知盲點強烈警示）、蘇格拉底式引導家教 (`tutor_messages`)、25 分鐘番茄鐘專注計時。
- **單一產出獨立設定 (SPEC-006)**：支援個別產出覆寫題目數（預設 30 題）、難度、語言、資訊圖表方向與風格、投影片格式（PDF/PPTX），採「全域預設 ➔ 課程設定 ➔ 講次覆寫」三層繼承。
- **研讀工作室與外觀自訂 (SPEC-009，已實作 v05，ADR-008 / ADR-009)**：左側圖示側欄五頁（研讀總覽、研讀工作室、弱點複習、學習紀錄、批次排程），側欄底部是使用方法、專注模式、設計與自訂；唱盤播放該講真實語音摘要（黑膠 / 弦波 / 環形 / 聲譜，播放中離開研讀工作室會縮到側欄成迷你播放器）；工作台把講義與各產出物、AI 家教放在同一處，三種版面、四種排列、可調欄寬；五組配色＋日光 / 暗夜 / 自動、字型與頭像偏好保存於本機 SQLite `ui_preferences`（`/api/preferences`，ADR-009）。介面原型歸檔於 `docs/design/`，`version_05_claude_template.html` 是目前介面的設計依據。

## 2. 本專案特有的規則

- **埠號**：正式 `HTTP_PORT=8768`；開發驗證 8769、隔離測試 8770。全機埠號以 `~/Desktop/projects/00 init_dev_env/PORTS.md` 為準，用新埠號前先查表並更新。啟動時若 8768 已被其他程式佔用，伺服器會在 log 中列出是哪個程式並停止。
- **命名與位置**：課程資料位於 `DATA_DIR/study/<學期>/<課程資料夾>/`（`01 Materials`..`05 Assignments`），未歸檔檔案位於 `DATA_DIR/scratch/<種類>/`；NotebookLM 產出檔 `<課程代號>_<講次>_<主題>_<類型>[-序號][_vN]`（例如 `115-1_CP90000_03_細胞膜_Quiz2-理解.md`）存放在 `<study_dir>/03 Notes/NotebookLM/<講次>_<主題>/`，NoteStudio 筆記在 `<study_dir>/03 Notes/NoteStudio/`，問答筆記在 `<study_dir>/03 Notes/QA_Notes/`（`03 Notes` 其餘個人隨筆不動）；上傳的自訂來源存 `<study_dir>/02 Handouts/_uploaded/`（無 `study_dir` 時存 `scratch/uploads/<課程代號>/`）；不足 30 題之待審查項目放 `DATA_DIR/needs_review/`。Gemini Notebook 內只加 `[講次]` 前綴。
- **每份 PDF 單獨生成**：生成每講產出時只勾選該份 PDF（`source_ids=[source_id]`）；整門課產出才勾選全部。
- **保持來源 ID**：重新掃描註冊課程時，講義未變更者必須保留原有 `source_id`，禁止重複上傳至遠端筆記本。
- **操作 Gemini Notebook 只在 `adapters/`**：notebooklm-py 為主、Playwright 補位（ADR-001），語系代碼指定 `zh_Hant`，語音副檔名使用 `.m4a`。
- **即時額度預檢與防護**：生成前必須讀取配額表（`quota_planner`），配額不足直接標記 `QUOTA_WAIT` 並安全等待，禁止無效重試；碰到每日/每週上限就等額度窗重置，不用多帳號繞過。
- **不可信內容與路徑（ADR-013）**：講義、文獻、網路研究來源與 Gemini 回覆一律當資料：前端用 `escHtml()`，`data-on-*` 動作參數用 `jsAttr()`，Markdown 經 `markdown_fragment()`（連結 scheme 白名單）；MCP 會新增、搬移、上傳或花額度的工具一律加 `confirm`。由使用者或 Agent 傳入的識別碼與路徑先過 `domain/path_safety.py`，只能落在 `DATA_DIR`、`STUDY_ROOT_DIR` 或課程登錄資料夾內。
- **網頁路徑一律用選的（2026-11-25 使用者定案）**：網頁上凡是需要檔案或資料夾路徑的地方，一律提供選擇方式（下拉選單、清單點選或資料夾／檔案挑選器），不要求使用者手打路徑；要新建的名稱（例如課本資料夾名）可以輸入，但要同時列出既有選項可直接選。新增或修改網頁功能時一併遵守，並在測試中檢查。
- **升級 notebooklm-py（SPEC-025 R2）**：版本鎖定在 `pyproject.toml` 的 `==`（目前 0.8.6），不可用 `uv lock --upgrade` 順手升級。學習網頁只用它的公開介面（ADR-020）：Studio 列表由 `adapters/notebooklm/studio_listing.py` 自己定義、經 `client.raw.call` 送出，下載 cookie 由 `session_cookies.py` 自己讀；另外用到公開的 `chat.ask`（觸發網頁生成）與 `artifacts.rename`（ISSUE-071）。Studio 列格式（類型代碼 10、`row[24]` 檔名與網址、`row[15]` 建立時間）是 Google 端的格式。要升級時：①改版前後都跑 `uv run python -m unittest tests.test_learning_site tests.test_studio_listing`（後者會檢查列表 RPC id 是否仍是 `gArtLc`）；②用真實帳號唯讀列一次某課的 Studio（`studio_listing.list_studio_rows`），比對學習網頁那一列的格式與 `tests/fixtures/notebooklm/site_row.json` 相同；③確認 `notebook.google.com` 網域與登入流程（SPEC-022）仍正常；④通過後才改 `pyproject.toml`、`uv lock`，並同步 `tests/test_notebooklm_py_pin.py` 的 `PINNED`。
- **網頁不寫 inline 事件與 inline script（ADR-019）**：主畫面 CSP 是 `script-src 'self'`。按鈕寫 `data-on-click="函式名(參數)"`（也有 `data-on-change`／`data-on-input`／`data-on-keydown`／`data-on-submit`，按鍵篩選用 `data-on-key="Enter"`、`"Mod+Enter"`），由 `studio-actions.js` 解析：只能呼叫用 `function 名稱` 宣告的頁面函式，參數只能是字面值、`this.value`／`this.checked`／`this.dataset.x`、`event`。需要運算式時寫成具名小函式。`tests/test_strict_csp.py` 會擋 `onclick=`、inline `<script>` 與呼叫不存在的函式。
- **網頁不寫 style= 與 <style>（ADR-021）**：主畫面 CSP 是 `style-src 'self'`。樣式寫 class，或 `data-style="prop:value"`（由 `studio-styles.js` 套用，屬性要在白名單內）；動態樣式表用 `new CSSStyleSheet()`＋`document.adoptedStyleSheets`。e2e 測試會擋 CSP 違規。
- **新的網頁腳本（SPEC-031 R16）**：第一行寫 `// @ts-check` 並加進 `jsconfig.json`，用到的其他檔全域函式在 `static/types/globals.d.ts` 宣告；`pnpm exec tsc -p jsconfig.json` 要通過。純函式在 `tests/js/*.test.mjs` 寫 `node --test` 測試。
- **背景工作（SPEC-031 R25）**：週期工作一律註冊到 `BackgroundScheduler`（`entrypoints/folder_sync.py:start_folder_sync`），不要自己開執行緒；新功能用組合（建立服務物件放在屬性上），不要再增加 mixin。
- **推送後看 CI（ISSUE-081、ISSUE-088）**：每次推送後執行 `uv run python scripts/ci_status.py --wait`（只看目前分支的 HEAD），紅燈就先修；也可看 README 的 CI 徽章。Dependabot 的 PR 由使用者決定是否合併，大版本不會自動提出。
- **發版門檻（SPEC-031 R28、SPEC-033 R4）**：`agentctl finish --tag` 出 v0.2 之前，TASK-036 中和真實產出有關的使用者測試（#12、#13、#15）必須已通過；沒通過就不發版。使用者決定暫停的任務用 `agentctl task defer`（不擋發版），等使用者實機驗收的用 `agentctl task wait-user`（擋 minor／major，不擋 patch）；不要為了發版直接改任務卡。
- **檔案留空間（SPEC-030 R8）**：程式檔（不含 `vendor/`）超過 450 行就依職責拆分，不要等到 500 行警告；名稱說明職責，不用 `_part2`／`_extras`。Python 類別用 mixin（`if TYPE_CHECKING:` 宣告共用屬性）或 Protocol 組合拆，原模組保留對外 import 路徑；網頁腳本拆成新檔並在 `index.html` 原檔前面載入。
- **網頁不用瀏覽器內建對話框（ISSUE-076）**：一律用頁內 `askText`／`askConfirm`／`askPick`（`studio-pickers.js`、`studio.js`）與 `showToast`；`tests/test_no_native_dialogs.py` 會擋 `prompt`／`confirm`／`alert`。
- **實機驗收用隔離環境**：`.env` 的 `DATA_DIR` 永遠優先，不能用環境變數改；要用真實介面測試時，以手動組的 `AppConfig`（暫存資料夾、資料庫複本、`auto_start_queue=False`、空的 `notebooklm_home`）在 8770 啟動，不碰真實資料。需要使用者本人操作的測試記在 [`docs/ROADMAP.md`](../ROADMAP.md) §3「待你測試」（去識別化，公開版也有；真實課程細節只寫在私人 repo 的 `.agents/tasks/TASK-036-checklist.md` §5），使用者問「還有什麼要做」時一併提醒。
- **請求防護（ADR-022）**：會改資料的 HTTP 方法由 `RequestGuardMiddleware` 擋跨站（`Origin`／`Sec-Fetch-Site`）與超量（JSON 2 MB、上傳 100 MB）。新增端點不用另外處理；要開放給其他網頁來源時加進 `HTTP_ALLOWED_ORIGINS`，不要關掉檢查。
- **錯誤用類型，不用字串判斷（ADR-022）**：services／domain 拋 `InvalidInputError`、`NotFoundError`（404）、`ConflictError`（409），訊息寫給使用者看的中文；路由用 `http_error(exc, 預設狀態碼)` 轉換。新服務在 `entrypoints/composition.py:build_core_services` 組裝一次，HTTP 與 MCP 共用。
- **資料庫時間一律 UTC**：新的時間欄位用 `adapters/db/base.py` 的 `UTCDateTime`，寫入前不用自己轉時區。
- **改資料表要跑遷移檢查**：新增 Alembic 遷移後跑 `uv run python scripts/db_migration_check.py`（只在暫存資料庫與真實資料庫的複本上跑，不碰真實檔案；`agentctl` 的 `dbcheck` 指令相同）。
- **異地備份**：`backup-export --to <資料夾>` 產生需要密碼才能解開的 `.nbsbak`；不能寫到 iCloud（`Mobile Documents`）路徑，`backup-restore` 只還原到空資料夾。
- **網頁型別與產生檔**：除了 `tsc -p jsconfig.json`，`scripts/js_global_check.py` 檢查跨檔全域名稱；改 HTTP 介面後跑 `scripts/gen_api_types.py`，增減功能後跑 `scripts/feature_inventory.py`（兩者都有測試擋過期）。
- **MCP 工具組**：新增 MCP 工具時判斷是否屬於日常學習，是的話加進 `entrypoints/mcp_toolsets.py` 的 `STUDY_TOOLS`（`--toolset study`／`MCP_TOOLSET=study`）。
- **新的網頁 script 放進合併區塊（ADR-023）**：`index.html` 的 `<!-- bundle:start -->`…`<!-- bundle:end -->` 之間的 script 由伺服器依序合併成 `/static/bundle.js`；新增一般 script 時放在區塊內正確的位置（相依的放後面），頂層程式不要用 `typeof` 檢查後面才宣告的 `let`／`const`。只有必須最早執行的（`studio-boot.js`、`studio-styles.js`）與 module 放在區塊外。
- **技術債只減不增（SPEC-033 R10）**：mixin、services 層的 `except Exception`、未型別腳本的型別提示都有上限（`tests/test_debt_ceilings.py`、`scripts/js_global_check.py` 的 `MAX_OTHER_NOTES`）；減少時把上限一起調低。例外要記 log，不可 `except Exception: pass`。
- **個別模組覆蓋率（SPEC-033 R6）**：`pyproject.toml` 的 `[tool.coverage_floors]` 列出曾經幾乎沒有測試的模組與下限，`scripts/coverage_floors.py` 在 CI 檢查。
- **功能檢討（SPEC-033 R12）**：每次發版前（第一次 2026-12-30）執行 `uv run python scripts/usage_review.py --days 28`，依 `docs/product/FEATURE_INVENTORY.md` 的去留規則把清單交給使用者決定。
- **測試不碰真實資料、登入與網路（ADR-024）**：測試一律用 `uv run python -m unittest discover -s tests -t . -b`（`-t .` 讓 `tests/__init__.py` 守衛先載入）。守衛把 `DATA_DIR`、`NOTEBOOKLM_HOME` 指向暫存資料夾、不讀專案 `.env`、擋掉非本機連線；需要外部服務的測試一律用 fake（`tests/dummy_client.py`），不要設 `NBS_ALLOW_NETWORK=1` 送進 CI。
- **發版與 GitHub Release（SPEC-034 R4）**：`agentctl finish --tag` 後，經使用者同意推送 commit 與標籤，再用 `python3 scripts/release_tag.py notes vX.Y.Z > notes.md && gh release create vX.Y.Z --notes-file notes.md` 建立 Release 頁面。`scripts/update.sh` 預設更新到最新標籤，所以標籤推上去使用者才會拿到。
- **資料庫還原一律用 `db-restore`（ISSUE-095）**：不要用複製檔案的方式取代 `app.db`（WAL 會蓋回）；`db-restore` 用 SQLite backup API 並先保留目前的資料庫。
- **公開開發與去識別化（ADR-027，取代 ADR-025）**：自 v0.1.5 起開發與發版直接在公開 repo `gemini-notebook-study-studio` 進行，私人 repo 已封存。範例、測試與文件一律維持去識別化，禁止寫入真實姓名、信箱或真實課程。
- **第一次使用要能用（SPEC-035）**：新功能要在空白安裝（沒有課程、未登入）下也顯示說明而不是「讀取中…」；`tests/e2e/test_first_run_e2e.py` 會擋。
- **資料搬移（ADR-026）**：新增存了檔案路徑的資料表欄位時，路徑一律放在 `DATA_DIR` 底下，匯入才會自動改寫；新增 `DATA_DIR` 下的資料夾時，判斷是否加入 `services/data_transfer.py` 的匯出清單（`CORE_FOLDERS`），並更新 `tests/test_data_transfer.py`。
- **網頁腳本載入**：大型函式庫（pdf.js 等）用到時才 `import()`，不要在模組頂端靜態載入；`tests/e2e/test_study_flow_e2e.py` 會檢查首頁沒有載入 pdf.js。
- **品質隔離門檻**：每份測驗必須達 30 題、全課程模擬考題數不足時，一律進入 `DATA_DIR/needs_review/` 隔離，工作狀態標為 `NEEDS_REVIEW`，並在總結報告中醒目標註。
- **本機周邊裝置預設關閉（ISSUE-102，2026-12-14）**：網頁要連本機其他服務（例如 ESP32 Companion Bridge `ws://127.0.0.1:8765`）時，預設不連線，由「設計與自訂」的開關（偏好設定，例 `companion`）啟用；連線失敗的錯誤瀏覽器會直接寫進主控台，程式擋不掉。驗證端到端測試時，要在**沒開**這些本機服務的情況下也跑一次，否則本機會掩蓋 CI 才看得到的錯誤。

- **不是 Python／npm 套件的測試工具（2026-12-14）**：k6、OWASP ZAP 與它需要的 Java 由 `uv run python scripts/test_tools.py install` 下載到專案內被 git 忽略的 `.tools/`（版本與官方 SHA-256 寫在腳本裡），不全域安裝、不裝 Docker Desktop；ZAP 的資料放 `.tools/zap-home`（ISSUE-110）。semgrep 和專案依賴衝突，用 `uvx semgrep@1.189.0` 執行。需要裝到專案外面的工具，列出用途與替代做法讓使用者決定。

- **瀏覽器自動化的除錯方法（ISSUE-116，2026-12-23）**：一次只改一個變數；同一個症狀要重現至少兩次、修正後要連續成功至少兩次，才能寫「已解決」或把 ISSUE 改成已根治；每個結論在 ISSUE 附上 log 與 DOM 快照（`DATA_DIR/logs/`）的路徑。同一個錯誤修過一次又出現，就停下來把「症狀、假設、改了什麼、結果」的時間軸給使用者看，再決定下一步。換驅動、換傳輸層這類改動先寫 ADR，等使用者決定。
- **Gemini 網頁版讀回覆（ISSUE-111、ISSUE-112）**：「生成完畢」要同時符合三件事：生成指示器消失、最後一則回覆的文字連續約 3 秒不變、含結束標記；不可把系統剪貼簿（`pbpaste`）當內容來源。輸出格式（結束標記、模組標記）要改之前先問使用者，改了就同步更新 prompt、`step_validator.py` 與測試，不要讓驗證器累積多種舊寫法。
- **這些情況先停下來問使用者（ISSUE-114、ISSUE-116、ISSUE-117）**：要改使用者指定的設定（模型、思考深度、章節範圍）時；要刪除遠端產出時（先列清單，用內容比較而不是用檔案大小）；同一章連續失敗兩次時；需要重啟正式服務但還有工作在跑時；檢查（行數、code-review-guard、docs check）擋下時，不可以壓縮程式碼、跳過檢查或改門檻過關。
- **狀態只經過工具改（ISSUE-114）**：排程與工作狀態只透過 HTTP、MCP 或 CLI 修改，不手改 `DATA_DIR/state/*.json` 或 `app.db`；工具不夠用就先補工具。從對話手動補回的內容也要經過 `step_validator.py`，並在狀態裡記下來源。
- **重啟正式服務前（ISSUE-117）**：正式服務（8768）有 `running` 工作時，不用 `launchctl kickstart -k` 重啟，也不結束 Gemini 用的 Chrome；改完程式在 8769 或 8770 驗證。真的要重啟，先暫停佇列、等執行中的工作結束，或先問使用者。
- **長時間工作要主動回報（ROADMAP R-01）**：超過 10 分鐘的批次，每完成或失敗一章就回報一次（狀態、下一步），不要等使用者一直問「進度如何」；失敗時同時說明會自動重試還是需要使用者決定。
- **一個 commit 一件事**：收工不可把多天、多個主題的改動併成一個 commit（2026-12-23 的 `30d00f2` 把約 3,000 行、CDP 驅動、Sites／Comics、KaTeX 一起提交，標題卻是「add docs/adr module」）；commit 標題寫實際改了什麼。

## 3. 和通用規範不同的例外（要寫理由）

- `static/types/api.d.ts` 不受檔案行數與註解審查（`[quality] exclude_paths`）：它由 `scripts/gen_api_types.py` 從 OpenAPI 產生，不能手改，`tests/test_frontend_types.py` 擋過期（SPEC-032 R13）。

## 4. 禁止事項

- 不修改、不搬移使用者課程資料夾中的 PDF（只讀）；唯一例外是使用者在網頁或 MCP（`confirm=True`）親自確認的整理動作：scratch 歸檔／撤銷歸檔（SPEC-016）、課本切割與把章節搬出 `02 Handouts`（SPEC-018）、`consolidate --apply`（ADR-015），且一律先預覽、不覆寫、不刪除。
- 程式不輸入、不保存 Google 密碼；登入由使用者在瀏覽器親自完成。圖書館（OpenAthens）帳密只能放 `.env` 的 `LIBRARY_EMAIL` / `LIBRARY_PASSWORD`（ADR-013）。
- 不自動刪除 Gemini Notebook 上的 notebook 或產出。

## 使用者習慣（收工時記錄）

> 收工時由 `agentctl closeout --habit project:...` 寫入；只適用本專案。
- Every Gemini fix needs a failing real-page test first and two real runs before Resolved（出處：對話 2026-12-23 / .agents/conversations/2026-12-23-1816-claude-code-summary.md）
