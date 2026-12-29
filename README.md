# gemini-notebook-study-studio

[![CI](https://github.com/chinkunlim/gemini-notebook-study-studio/actions/workflows/ci.yml/badge.svg)](https://github.com/chinkunlim/gemini-notebook-study-studio/actions/workflows/ci.yml)

**Gemini Notebook 學習工作室**（Gemini Notebook 即原本的 NotebookLM，2026-07-16 改名）是一套專為大學與進修課程設計的自動化講義複習套件生成系統。使用者只需將每門課的講義 PDF 放入對應的資料夾，程式便會自動建立 Google Gemini Notebook 筆記本、上傳 PDF、逐份單獨勾選來源並生成完整學習套裝（音訊摘要 Audio Overview、30 題階梯式測驗 Quiz、重點閃卡 Flashcards、心智圖 Mind Map、期末模擬考 Mock Exam），自動將產出更名、轉檔為 Markdown 與列印用 PDF 下載至本機，並提供本機 Web 儀表板與 MCP 伺服器供 AI 助手對話操作。

## 核心特色

- 📚 **資料夾批次映射**：一個資料夾 = 一門課 = 一本 Gemini Notebook 筆記本，自動剖析講義編號與主題名稱，支援本機資料夾挑選器。
- 🎯 **單一來源精準生成**：生成每講教材時只勾選該份 PDF，確保產出內容精確不互相污染。
- 📝 **30 題階梯式題庫**：自動整併基礎題、理解題與模擬考題，支援品質檢驗；題數不足時自動隔離至 `needs_review/`。
- 🎓 **學生研讀工作台 (Study Portal)**：線上互動測驗即時評分、個人錯題筆記本、3D 翻轉閃卡、分段音訊播放器與一鍵匯出 Anki 間隔重複牌組。
- 📄 **多格式轉檔輸出**：測驗轉為 Markdown 與列印用 PDF；閃卡輸出為 Markdown 與 Anki CSV；心智圖輸出為 Markdown 與 Mermaid；資訊圖表自動適配直式、A4 PDF、iPad Air 4 與 MacBook Pro 14 吋；報告輸出排版 HTML。
- 🔁 **版本化重新生成**：支援在不覆蓋既有產出的前提下生成新版本（v2、v3…），筆記本與檔名同步自動版號管理。
- 🔄 **斷點續傳與配額防護**：讀取 Gemini Notebook 即時額度表，支援 5 小時與每週額度窗預估，額度用盡自動進入安全等待並排程無縫續跑。
- 🧠 **學習心理學輔助**（SPEC-008）：內建離線 PDF.js 講義閱讀器並色彩對應核心重點（支援點擊重點單次精準跳頁、視窗縮放即時重繪標記位置、自適應單行/雙行標題按鈕與雙欄視窗吸頂固定）、艾賓浩斯遺忘曲線記憶強度評估、連續天數熱圖、作答信心比對（sure-but-wrong 盲點警示）、跨講混合複習、蘇格拉底式引導家教與 25 分鐘番茄鐘。
- 📅 **學生研讀計畫**（SPEC-007）：動態規劃今日研讀「Today」清單、考前倒數天數、AI 詳解自動快取與間隔複習排程。
- ⚙️ **產出細部自訂**（SPEC-006）：支援個別產出覆寫題目數、難度、語言、圖表風格與投影片格式（PDF/PPTX），三層設定自動繼承。
- 🎨 **研讀工作室與外觀自訂**（SPEC-009 / ADR-008 / ADR-009）：黑膠擬態與多視覺唱盤（支持迷你浮動與曲線飛行動畫）、雙欄研讀可於右側原地切換「課程目錄 / 研讀工具」、工作台統一檢視 9 大產出物、側欄分頁與獨立「設計與自訂」分頁、雙軌 RWD 及資料庫持久化介面偏好與離線字型。
- 📖 **學術文獻收集與 Gemini 文獻總庫**（SPEC-012 / ADR-011 / ADR-014）：完整整合 `literature-fetch`，支援 APA/DOI/自由文字核對（Crossref / OpenAlex / OpenLibrary / 華藝）、OA / EBSCO / OpenAthens 授權下載、人工驗證模式、`scratch/literature/` 暫存與統一學習目錄（`study/<學期>/<課程>/01 Materials..05 Assignments`）歸檔、PDF.js 內嵌預覽、Excel 式多欄排序篩選、APA 7 清單匯出，以及自動同步至 Gemini `Literature Library` 跨文獻問答與 7 段式 Literature Review 生成（含配額等待自動續傳）。
- 📝 **note-studio 模組化學習筆記**（SPEC-013 / ADR-012）：7 個可自行修改的模組提示詞（心智圖、詳細大綱、QEC、康乃爾、比較矩陣、費曼、複習題），以 Gemini 網頁版為主（內建三端 Chrome CDP 登入／登出入口，ISSUE-053）、Gemini Notebook 為備用，生成並縫合成每章一份保留語意標記的 `.md`，存到 `<study_dir>/03 Notes/NoteStudio/`；可推回筆記本來源、匯入舊 note-studio 筆記。
- 🛡️ **本機安全模型**（ADR-013）：講義、文獻與 AI 回覆一律當資料處理（HTML 跳脫、連結白名單、CSP），全庫 57 支變更類 MCP 工具於 `confirm=False` 時統一回傳 `{"confirmed": false, "warning": ...}`，路徑只能落在 `DATA_DIR` / 學習資料夾內，文獻背景工作由 `RunLock` 跨程序鎖保護（ISSUE-057），瀏覽器設定檔權限 700 / 憑證 600。
- 👀 **自動監看與提醒**（SPEC-027／028／029）：網頁開著就監看 `study/`——新講義登錄排程、新章節加入講次、整本課本提示切割；新科目資料夾自動補齊 01–05 並出現加入卡片；講義遺失或被更新、新資料夾與課本都會發 macOS 通知。
- 📚 **課本切割與學習網頁**（SPEC-018／020／021）：整本課本依書籤切成章節並當講次（多本課本時先選資料夾）；每講產生互動學習網頁，在沙箱中開啟並保存作答進度。
- 🔐 **真的 Chrome 登入**（SPEC-022／ADR-017）：Gemini Notebook 登入與文獻下載都用正常啟動的 Chrome（獨立資料夾），Google 不再擋、Cloudflare 勾選一次即可通過。
- ⏱️ **ESP32 桌面裝置同步**（SPEC-038）：番茄鐘與語音播放可同步到 ESP32 Companion（經本機 Bridge `ws://127.0.0.1:8765`）；預設關閉，在「設計與自訂 → 專注習慣」打開「同步 ESP32 桌面裝置」才會連線（ISSUE-102）。
- 🌐 **三大操作入口**：完整 CLI 指令集（含 `literature` 與舊資料整併 `consolidate`）、FastAPI 本機儀表板（`127.0.0.1:8768`），以及供 Claude Code、Antigravity、Open WebUI 呼叫的 MCP 伺服器集群與 OpenAPI 路由。

## 快速開始

### 1. 第一次在這台電腦使用

1. 取得程式（已在本機則略過）：

```bash
git clone https://github.com/chinkunlim/gemini-notebook-study-studio.git && cd gemini-notebook-study-studio
```

2. 檢查並修復環境（啟用 git hooks、建立 `.env`、建立 `DATA_DIR`、檢查 uv）：

```bash
python3 scripts/agentctl.py doctor --fix
```

3. 打開 `.env` 設定資料目錄與埠號（`.env` 不會進 git，資料全數存放於專案外的 `DATA_DIR`）：

```bash
# 預設位置例如：
DATA_DIR=/Users/username/Desktop/projects-data/gemini-notebook-study-studio
HTTP_PORT=8768
# 選用：文獻下載用的圖書館（OpenAthens）帳號與學校設定；只放圖書館帳密，不放 Google 密碼（ADR-013）
LIBRARY_EMAIL=
LIBRARY_PASSWORD=
OPENATHENS_DOMAIN=
EBSCO_PROFILE=
```

4. **【全新安裝】一個指令完成**：檢查工具、建立 `.env` 與 `DATA_DIR`（不覆蓋既有設定）、依 `uv.lock` 安裝依賴、資料庫遷移、建立 `study/` 與 5 個 `scratch/<kind>/`。重複執行是安全的：

```bash
./scripts/install.sh
```

資料目錄結構（位於專案資料夾外的 `DATA_DIR`）：
- `DATA_DIR/study/<學期>/<課程資料夾>/<分類>/`：唯一課程資料夾（預設分類 `01 Materials`、`02 Handouts`、`03 Notes`、`04 Homework`、`05 Assignments`，可用 `.env` 的 `STUDY_CATEGORIES` 自訂；只有 `02 Handouts` 內的 PDF 會成為講次）。
- `DATA_DIR/scratch/<種類>/`：未歸檔與撤銷歸檔暫存區（`literature`、`notes`、`outputs`、`uploads`、`unarchived`）。
- 選用：若需從獨立版 `note-studio` 匯入舊筆記，可在 `.env` 設定 `LEGACY_NOTE_STUDIO_DIR=/path/to/note-studio/output/courses`。

### 2. 日常／後期平滑更新（核心規則 14）

更新程式時會完整保留專案外的 `DATA_DIR`、`db/app.db` 學習紀錄與本機 `.env` 設定，不會覆蓋既有課程資料：

**【後期更新】一個指令完成**（先關閉網頁伺服器）：快轉到最新的**發布版本**（例如 `v0.1.1`，已驗收）、同步依賴、把資料庫備份到 `DATA_DIR/backups/db-<時間>/`，再遷移資料庫並補建資料夾。要拿開發中的 main 最新程式加 `--main`；程式已是最新時加 `--no-pull`：

```bash
./scripts/update.sh
```

**【搬到新電腦或新版本：匯出全部資料 → 匯入】**（SPEC-036）

舊的安裝匯出（課程、講義、產出、測驗、複習、筆記、文獻、偏好設定，一個 `.tar.gz` 檔）：

```bash
uv run notebooklm-batch-studio data-export
```

- 預設寫到 `DATA_DIR/exports/`，可加 `--to <資料夾>`；`--with-deleted`、`--with-logs` 一起帶走 deleted 與紀錄檔；`--with-sign-in` 連 Gemini Notebook 登入資料一起帶走（含 Google 工作階段，檔案請自己保管）。
- 網頁：「學習紀錄 → 搬移資料」按「匯出全部資料」，可直接下載。

新的安裝（全新、還沒有課程）把檔案放到「下載項目」或「桌面」後匯入：

```bash
uv run notebooklm-batch-studio data-import --from ~/Downloads/studio-export-<時間>.tar.gz
```

- 先關閉新安裝的網頁伺服器（或改用網頁「學習紀錄 → 搬移資料」，從清單選檔案匯入）。
- 匯入前會顯示課程數與大小並詢問；每個檔案都會比對 SHA-256；資料庫自動遷移到新版；所有路徑改成新安裝的 `DATA_DIR`；最後回報課程、講次、產出數量與缺少的檔案。
- 只會匯入到還沒有課程的安裝，不會合併或覆寫既有資料；匯入前的資料庫會先備份到 `backups/`。

**【登入時自動啟動（選用）】**：每週備份、監看資料夾、筆記排程與額度續跑只在網頁伺服器開著時執行。要開機登入就自動啟動（只綁 127.0.0.1，當掉會自動重啟）：

```bash
python3 scripts/autostart.py install
```

`python3 scripts/autostart.py status` 查看、`uninstall` 移除。

**【更新出問題時回到前一版】**（先關閉網頁伺服器與 MCP）：

1. 程式回到前一個版本：`git switch --detach v0.1.0`（版本見 `git tag`；之後要回來用 `git switch main`）。
2. 同步依賴：`python3 scripts/agentctl.py setup --install`
3. 資料庫放回更新前的備份（會先自動保留目前的資料庫；**不要直接複製 app.db**，WAL 檔會讓複製無效）：

```bash
uv run notebooklm-batch-studio db-restore --from "<DATA_DIR>/backups/db-<更新時間>/app.db"
```

4. 啟動後執行 `uv run notebooklm-batch-studio db-check`。整個流程可先用 `uv run python scripts/rollback_drill.py` 在暫存資料上演練。

- 若本機還留有舊版 `input/courses`、`output/courses`、`midterm-submission` 或 `LEGACY_NOTE_STUDIO_DIR` 舊資料，先用 `--dry-run` 預覽整併計畫表，確認無誤後才加 `--apply`：

```bash
uv run notebooklm-batch-studio consolidate --dry-run
```

> 建議執行真實資料 `--apply` 前先停止 Web 伺服器，並將 `DATA_DIR/db/app.db` 備份至 `DATA_DIR/backups/`。

### 3. 登入身分檢查與啟動 (Auth)

```bash
uv run notebooklm-batch-studio login --browser
```

會開啟一個真的 Chrome（獨立資料夾 `<DATA_DIR>/state/notebooklm_chrome_profile`），請在視窗中親自登入 Google；程式確認 Gemini Notebook 接受這次登入後才存檔，不會覆蓋原本可用的登入（SPEC-022、ADR-017）。也可在網頁「設計與自訂 → 登入狀態」按「登入」，或用 HTTP `POST /api/notebooklm/login`、MCP `notebooklm_login(confirm=True)`。

之後可用下列指令確認憑證是否存在且有效（只檢查，不會開瀏覽器）：

```bash
uv run notebooklm-batch-studio login
```

系統共管理三組獨立的本機登入設定（可於 Web UI「設計與自訂」、HTTP `GET /api/system/sign-ins` 或 MCP `get_sign_in_status` 唯讀檢視狀態，不會讀取 Cookie 或 Token 明文）：
- **NotebookLM**：`~/.config/gemini-notebook-study-studio`（`notebooklm_home`，由 `login --browser` 或網頁「登入」按鈕以真 Chrome 建立）
- **Gemini 網頁（note-studio）**：`<DATA_DIR>/state/gemini_profile`（於網頁「筆記生成 → 登入 Gemini」或 `/api/notes/gemini/login` 建立）
- **文獻／圖書館瀏覽器**：`<DATA_DIR>/state/literature_browser_profile`（配合 `.env` 的 `LIBRARY_EMAIL` / `LIBRARY_PASSWORD`，下載需認證 PDF 時由瀏覽器建立；以真 Chrome＋CDP 執行，不帶自動化標記，ADR-017）

---

## 日常操作指令 (CLI)

### 1. 批次處理課程講義

將包含 PDF 講義的資料夾加入排程並開始處理：

```bash
uv run notebooklm-batch-studio batch /path/to/BIO101 /path/to/CS101 --profile full
```

產出組合選項 (`--profile`)：
- `full`：完整學習包（Audio, Quiz × 3, Flashcards, Mind Map, 考前模擬考）
- `quiz-only`：僅生成各講 30 題測驗
- `exam-prep`：期末考衝刺包（各講模擬考題、整門課模擬考、全課程總心智圖）

加上 `--wait-quota`：額度用完時不結束，等額度重置後自動繼續，全部完成才結束。

### 2. 檢視進度與狀態

```bash
uv run notebooklm-batch-studio status
```

### 4. 檢查進度、舊資料整併 (`consolidate`) 與納管既有產出 (`adopt-outputs`)

- **整併舊資料夾至 `study/`（預設 `--dry-run`，先檢查計畫表再套用）**：

```bash
# 預覽將搬移／改名／合併的計畫（輸出報表到 DATA_DIR/diagnostics/，不改任何檔案與 DB）
uv run notebooklm-batch-studio consolidate \
  --folder 115-1/生物統計=CP__91000-生物統計學 \
  --map 115-1=115-1_CP91000 \
  --assign midterm-submission=115-1_GC90310:ASSIGNMENTS/期中專題 \
  --restore 115-1-20261112-182701=115-1_CP90210:OUTPUTS

# 核對無誤且 Web 伺服器已暫停後，正式套用（deleted/ 採複製不搬原檔，note-studio 略過 版本/ 與 layout/）
uv run notebooklm-batch-studio consolidate ... --apply
```

- **從既有 `03 Notes/NotebookLM/` 建立產出紀錄（SPEC-015）**：
  - 適用時機：整併或從 `deleted/` 複製還原既有產出後，將本機產出檔登錄為 `status=done`（`source_origin="adopted"`），不呼叫 Gemini Notebook、不改動檔案、不排入生成佇列。
  - **Web UI**：批次排程 → 點選課程 → 進階工具 →「從既有檔案建立產出紀錄」（自動先顯示 `dry-run` 預覽數量與講次摘要，按確定才寫入）。
  - **HTTP / MCP**：`POST /api/courses/{code}/adopt-outputs`（`{"dry_run": true}` / `false`）或 MCP 工具 `adopt_existing_outputs(code, dry_run=True, confirm=False)`。

### 5. 目錄自動監看與背景整理（SPEC-027／028／029）

**網頁伺服器開著就會自動監看，不用另外執行指令**（`.env` 的 `WATCH_IN_WEB=true`，預設開啟）。只監看已登錄課程：

| 放進哪裡 | 自動做什麼 |
|---|---|
| `02 Handouts/` 新 PDF | 登錄為新講次並排程（以課本章節為講次的課程會略過並提示，ISSUE-073） |
| `01 Materials/<課本>/`（已切割的章節資料夾）新 PDF | 加入講次，**不排程**（到網頁按「開始生成」） |
| `01 Materials/` 最上層的整本課本 | 只提示到網頁「預覽並切割」 |

另外每 60 秒在背景整理一次（不呼叫 Gemini、不排程、不搬動檔案）：
- 在 `study/<學期>/` 新建的科目資料夾（有沒有課號都可以）與已登錄、未封存的課程，補齊 `01 Materials`～`05 Assignments`；「批次排程」頁出現「偵測到新課程資料夾」卡片，按「加入課程…」打開已選好資料夾的精靈（沒有課號的資料夾在精靈填課號）。
- 檢查每個講次的 PDF：被刪除或改名 →「講義遺失」，同檔名但內容改了 →「講義已更新」（卡片提示，不自動重新上傳）。
- `scratch/literature/` 與課程 `Literature_Review/` 的新 PDF 自動加入文獻清單（不連網查詢）。
- 新課程資料夾、待切割的整本課本、講義遺失／更新各發一次 macOS 通知（`NOTIFY_ON_COMPLETE`；已通知清單在 `DATA_DIR/state/notified.json`）。

沒有開網頁時也可以只開監看：

```bash
uv run notebooklm-batch-studio watch
```

### 5. 啟動 Web 儀表板與 MCP 伺服器

**最簡單：雙擊開啟。** 第一次先建立 App，以後雙擊「Gemini Notebook 學習工作室」即可（可以拖到 Dock）：

```bash
zsh scripts/build_mac_app.sh
```

雙擊後：
- 伺服器沒開的話，會在背景自動啟動，log 寫到 `DATA_DIR/logs/launcher.log`。
- 用 Chrome 的 App 模式全螢幕開啟：沒有網址列、分頁、書籤，也就是「專注模式」。按 `⌃⌘F` 可以離開全螢幕。
- 沒有安裝 Chrome 時，改用預設瀏覽器開啟。側欄底部的「專注模式」也能切換全螢幕。

也可以手動啟動本機 FastAPI 服務（預設綁定 `http://127.0.0.1:8768`；埠號被佔用時會顯示是哪個程式在用。全機埠號總表見 `00 init_dev_env/PORTS.md`）：

```bash
uv run notebooklm-batch-studio web
```

- 網頁儀表板：瀏覽器開啟 `http://127.0.0.1:8768/`
- OpenAPI 規格與文件：`http://127.0.0.1:8768/docs`（可作為 Open WebUI 工具伺服器）
- MCP 端點：供 AI 代理人透過 MCP Client 連線協同

網頁服務啟動後會自動處理佇列（`.env` 的 `AUTO_START_QUEUE=true`）。額度用完的工作會顯示「⏸ 等待額度，預計 HH:MM 自動繼續」，網頁服務開著時間到就自己接著跑。

網頁有 7 個頁面（左側側欄；手機在底部，可左右捲動），側欄底部是「使用方法」「專注模式」「設計與自訂」：
- **研讀總覽**：今天的學習循環（照研讀計畫）、章節路線、掌握程度、各講步驟、記憶強度與本週紀錄；「繼續研讀」回到上次停的地方。
- **研讀工作室**：選課程與講次（課程目錄），唱盤播放該講的語音摘要（黑膠、弦波、環形、聲譜四種視覺；播放中離開會縮到側欄成迷你播放器）。工作台把講義（PDF 與重點畫線）、影片摘要、學習網頁、報告、NoteStudio 筆記、心智圖、資訊圖表、簡報、漫畫、測驗、學習卡、AI 家教、問答筆記放在同一處；三種版面、四種排列、可調欄寬與收合。
- **弱點複習**：錯題集（詳解、問 Gemini Notebook 為什麼、匯出 Anki）與今日到期學習卡。
- **文獻收集**：貼上 APA、DOI 或標題，辨識並下載 PDF，歸檔到課程資料夾，匯出 APA 7 清單，同步到 Gemini 文獻總庫並產生 Literature Review。
- **筆記生成**：用 Gemini 網頁版（或 Gemini Notebook）把一講講義整理成單章 `.md` 筆記，可排程、暫停與續跑。
- **批次排程**：課程清單、課程設定（語言、考試日期、題數、各產出物的形式、補充指示）、產出內容、依講次分組的生成項目（Prompt、單項設定、下載、重新生成 v2/v3…）、進行中與額度；「加入課程」用點選資料夾的精靈。額度用完的工作會在額度重置後自動繼續。
- **學習紀錄**：跨學期的課程、測驗、複習與記憶強度總覽，學習指標與目標，資料照護（匯出、資料庫檢查、清理 `deleted/`）。
- **設計與自訂**（側欄底部）：配色（五組＋自訂）、日光 / 暗夜 / 自動、介面風格、研讀版面、產出物排列、播放器視覺、頭像（預設不顯示名字，可自己填縮寫）、字型、離線資料、遠端裝置、資料庫備份。

設定記在這台電腦（`DATA_DIR` 的 SQLite，`/api/preferences`，ADR-009）：換瀏覽器或清快取都還在，「全部恢復預設」一鍵還原。

字型與圖示都內建在 `static/vendor/`，離線也能顯示。「設計與自訂 → 字型」可以：
- 內文、標題各自選：內建 Noto Sans / Serif TC、Mac 的蘋方 / 宋體，或已下載的 Google Fonts。
- 輸入 Google Fonts 上的字型名稱（例如 `LXGW WenKai TC`）按「下載」，存到 `DATA_DIR/fonts/`，之後離線也能用（MCP：`install_google_font`）。

---

## 線上示範頁（GitHub Pages）

`docs/demo/index.html` 是不用伺服器的單一網頁：用目前的介面，搭配虛構的 BIO101「細胞與分子生物學」與 CHEM110「普通化學」課程（講義 PDF、語音、測驗、學習卡、錯題都是假的），所有操作只存在瀏覽器裡。圖示、字型與 pdf.js 從公開 CDN 載入。

- 線上版：<https://chinkunlim.github.io/gemini-notebook-study-studio/demo/>（公開 repo [gemini-notebook-study-studio](https://github.com/chinkunlim/gemini-notebook-study-studio) 的 GitHub Actions 每次更新自動產生，`.github/workflows/pages.yml`）
- 本機產生：`uv run python scripts/build_demo.py`（產生檔不提交到 git）
- 內容在 `scripts/demo/`：`demo-data.js`（虛構課程）、`demo-mock.js`（在瀏覽器裡回應所有 API）、`demo-overrides.js`（示範版才需要的調整）

## 開發與測試

執行靜態架構審查（註解、分層、秘密檢查、目錄樹檢查）：

```bash
python3 scripts/agentctl.py check
```

執行完整單元與離線整合測試：

```bash
uv run python -m unittest discover -s tests -t . -b -v
```

改程式時的快速檢查（跳過 `tests/e2e` 瀏覽器測試，約一半時間；commit 前仍要跑上面的完整測試）：

```bash
uv run python scripts/test_fast.py
```

其他檢查（SPEC-031）：

```bash
pnpm install && pnpm exec tsc -p jsconfig.json   # 網頁腳本型別檢查（// @ts-check）
node --test tests/js/*.test.mjs                   # 網頁純函式單元測試
uv run playwright install chromium                # 端到端與瀏覽器測試需要的 Chromium（沒有就跳過）
uv run coverage run -m unittest discover -s tests -t . -b && uv run coverage report
uv run pip-audit --skip-editable                  # 依賴漏洞掃描
uv run python scripts/spec_trace.py               # SPEC-030 起每個驗收情境都要有測試，較舊的規格至少一個測試
uv run python scripts/js_global_check.py          # 網頁腳本跨檔全域名稱檢查
uv run python scripts/db_migration_check.py       # 遷移檢查（暫存資料庫＋真實資料庫的複本，不碰原檔）
uv run python scripts/feature_inventory.py        # 重新產生 docs/product/FEATURE_INVENTORY.md
uv run python scripts/coverage_floors.py          # 個別模組的覆蓋率下限（先跑 coverage run）
uv run python scripts/usage_review.py --days 28   # 列出沒用過或很久沒用的功能（發版前檢討）
uv run python scripts/ci_status.py --wait         # 推送後查看 GitHub CI 與 Pages 結果
```

選用的測試工具（2026-12 安裝，尚未全部接進測試與 CI，見 `docs/ROADMAP.md` R-13；說明見 `docs/TEMPLATE_FEEDBACK.md` F10）：

```bash
uv run bandit -r src -q                           # Python 資安掃描
uv run pip-licenses                               # 套件授權（不可有 AGPL）
uvx semgrep@1.189.0 --config auto src             # 規則式掃描（和專案依賴衝突，所以用 uvx 獨立執行）
uv run st run http://127.0.0.1:8770/openapi.json  # schemathesis：依 API 說明書送各種輸入（先開隔離伺服器）
uv run locust -f <locustfile> --host http://127.0.0.1:8770   # 負載測試（只對隔離伺服器）
pnpm exec lighthouse http://127.0.0.1:8770/       # 效能、無障礙與 PWA 報告
uv run python scripts/test_tools.py install       # 下載 k6、OWASP ZAP 與 Java 到專案內的 .tools/（核對官方檢查碼）
uv run python scripts/test_tools.py run k6 -- version
uv run python scripts/test_tools.py run zap -- -cmd -quickurl http://127.0.0.1:8770 -quickout zap.html
```

hypothesis、respx、time-machine、vcrpy、pytest、mutmut、pytest-benchmark、pytest-bdd、axe-playwright-python 是測試用的函式庫，已裝在開發依賴。

### 手機、平板與離線

- **離線**：網頁開過一次後，沒有網路也能打開；看過的講義、測驗、學習卡、重點會從快取讀取。新增或修改要等連線恢復。
- **從手機連線（Tailscale）**：在 `~/.config/notebooklm-batch-studio/secrets.env`（權限 600，不放專案 `.env`）設 `HTTP_API_TOKEN`，並把 Tailscale 主機名稱加進 `HTTP_ALLOWED_HOSTS`（設定後會取代預設值，要保留 `127.0.0.1, localhost`，例：`HTTP_ALLOWED_HOSTS=127.0.0.1, localhost, <你的 Mac>.ts.net`），再執行 `tailscale serve --bg <HTTP_PORT>` 提供 https（伺服器仍只綁 127.0.0.1；關閉用 `tailscale serve --https=443 off`）；手機第一次打開 `https://<你的 Mac>.ts.net/?token=<HTTP_API_TOKEN>`，這台裝置之後會記住（cookie 只放這台裝置自己的 session，不放 token）。「設計與自訂 → 遠端裝置」可看到每台裝置並個別撤銷（MCP：`list_remote_devices`、`revoke_remote_device`）。錯誤 token 10 分鐘內 10 次後會暫時拒絕。本機（127.0.0.1）不需要 token。
- **iPhone／iPad 離線需要 https**：瀏覽器只在 https（或本機 127.0.0.1）啟用離線功能。從手機請用 `tailscale serve` 的 `https://….ts.net` 網址；用 `http://` 連線時網頁可用，但不會有離線快取。
- **清除離線資料**：設計與自訂 →「離線資料」可清掉這台裝置快取的頁面與檔案（最多 300 頁、40 個檔案，舊的會自動淘汰）；token 失效（401）時也會自動清除。
- **鎖定畫面播放**：iPhone／iPad 鎖定螢幕時語音摘要會繼續播放，可在鎖定畫面暫停或前後跳 15 秒。

### Open WebUI 與資料照護

- Open WebUI 建議掛 `http://127.0.0.1:8768/openapi-study.json`（只有 15 個學習查詢工具，模型比較不會選錯）；完整 API 仍在 `/openapi.json`。
- 給 Claude Code 等 MCP 用戶端：`uv run notebooklm-batch-studio mcp --toolset study`（或 `.env` 的 `MCP_TOOLSET=study`）只開 23 個日常學習工具；預設 `full` 是全部工具。完整清單見 [`docs/product/FEATURE_INVENTORY.md`](docs/product/FEATURE_INVENTORY.md)。
- 學習指標可以設目標（每週完成講次、測驗進步幅度）：學習紀錄頁的指標卡片會顯示達成度；HTTP `PUT /api/insights/goals`，MCP `set_learning_goals`。
- 學習紀錄頁的「資料照護」：匯出學習資料（CSV）、立即檢查資料庫並備份、永久刪除 `deleted/` 裡超過 90 天的項目（需確認）。網頁伺服器每 7 天也會自動檢查資料庫並備份（保留最新 8 份，較舊的移到 `deleted/backups/`）；命令列：`uv run notebooklm-batch-studio db-check`。也會顯示 `DATA_DIR` 各資料夾占用的空間。
- 異地加密備份（例如放到外接硬碟）：`uv run notebooklm-batch-studio backup-export --to <資料夾>`，會詢問密碼（至少 8 字）；加 `--with-env` 也一起加密放入 `.env`，加 `--with-notes` 一併放入每門課 `03 Notes` 的筆記與產出（講義 PDF 是原檔，不放）。不能寫到 iCloud 資料夾。
- 還原：`uv run notebooklm-batch-studio backup-restore --from <檔案.nbsbak> --to <新的空資料夾>`。程式會檢查還原的資料庫，然後列出接回步驟（停止服務 → 舊資料庫改名保留 → 複製還原的資料庫 → 筆記複製回 study/ → 啟動後 `db-check`）。程式不會自動覆寫現有資料。

---

## 待辦與待驗收

暫停中的功能、需要你本人測試的項目與發版門檻在 [`docs/ROADMAP.md`](docs/ROADMAP.md)。

## 授權與使用聲明

- 本專案以 [MIT 授權](LICENSE) 釋出。
- 本工具透過 [notebooklm-py](https://pypi.org/project/notebooklm-py/) 使用 Google Gemini Notebook（NotebookLM）的**非官方**介面，與 Google 無關。Google 可能隨時變更服務，使用前請確認符合 Google 的服務條款，並自行承擔帳號與額度的風險。
- 文獻下載只透過開放取用來源，或你所屬機構授權的管道（例如圖書館 OpenAthens／EBSCO）。下載的 PDF 請依著作權與機構授權條款使用，不要公開散布。
- 學習資料（講義、筆記、學習紀錄、登入資料）都只存在你自己的電腦（`DATA_DIR` 與 `~/.config/gemini-notebook-study-studio`），程式不會上傳到任何第三方，除了你選擇送到 Gemini Notebook 生成的講義。

## 和 AI Agent 一起開發

本專案使用標準 Agent 開發工作流程。`.agents/` 是開發框架（`agentctl` 指令、git hooks、程式碼審查與規則檔、AI Agent 用的 skills），**只在開發時用到，執行程式不需要它**；一般使用者照「快速開始」安裝即可。使用 Claude Code、Antigravity、Cursor 等工具時，直接以口語對話下達指令：

| 你說 | Agent 會做 |
|---|---|
| 「開工」「繼續上次的」 | 查看交接看板、上次下一步、待接手任務 (`agentctl status`) |
| 「新功能：…」 | 建立任務卡，遵循 TDD 撰寫測試與程式碼 |
| 「commit」 | 通過檢查後執行本機 commit（英文訊息，不自動推送） |
| 「去上課」「先暫停」 | 記下目前進度，儲存 WIP 狀態 |
| 「收工」 | 跑測試、生成逐字稿與摘要、更新交接看板、commit |
| 「推上去」 | 列出未推送 commits，等待使用者確認後推送 |
| 「出版本」「專案完成了」 | 執行完工驗收；`--tag` 時自動升版並建立本機 tag |

完整對照表請參閱 [`AGENTS.md`](AGENTS.md)。

---

## 文件索引 (Docs Map)

- [`AGENTS.md`](AGENTS.md) — Agent 團隊規則與標準作業流程
- `.agents/handoff/LATEST.md` — 即時交接看板與歷史記錄
- [`docs/architecture/ARCHITECTURE.md`](docs/architecture/ARCHITECTURE.md) — 系統架構圖、五層依賴與核心流程
- [`docs/architecture/PROJECT_TREE.md`](docs/architecture/PROJECT_TREE.md) — 完整目錄樹與檔案標記
- [`docs/specs/SPECS.md`](docs/specs/SPECS.md) — 需求規格書總表（SPEC-001 ~ SPEC-015）
- [`docs/adr/DECISIONS.md`](docs/adr/DECISIONS.md) — 架構決策記錄庫（ADR-001 ~ ADR-014）
- [`docs/known-issues/KNOWN_ISSUES.md`](docs/known-issues/KNOWN_ISSUES.md) — 已知問題與踩坑排查庫（ISSUE-001 ~ ISSUE-068）
- [`docs/standards/PROJECT_RULES.md`](docs/standards/PROJECT_RULES.md) — 本專案特有規則（領域名詞、埠號 8768、安全禁忌）
- [`alembic/DB.md`](alembic/DB.md) — 資料庫模型遷移與 11 張實體資料表綱要指南 (SQLite / SQLAlchemy)
