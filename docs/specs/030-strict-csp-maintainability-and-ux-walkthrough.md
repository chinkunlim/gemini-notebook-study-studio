# SPEC-030：嚴格 CSP、程式檔留出空間、測試輸出清楚、UI/UX 實際走一輪

- **狀態**：Implemented <!-- Draft | Approved | Implemented | Deprecated -->
- **日期**：2026-12-01
- **相關任務 / ADR**：2026-12-01 多角度審查（使用者：「其他都要解決、UI/UX 要解決」）／ADR-019（本規格的決策）、ADR-013、ADR-008；ISSUE-079、ISSUE-080

## 1. 目標

2026-12-01 審查時，開發者與 UI/UX 角度找出以下問題，這份規格要把它們解決：

1. **CSP 打折**：網頁主畫面有 249 個 inline 事件（`onclick=` 等）和 1 段 inline `<script>`，CSP 只好允許 `script-src 'unsafe-inline'`。只要有一處忘了跳脫，資料就能被當成程式碼執行。
2. **檔案卡在上限**：38 個程式檔落在 470–500 行，剛好在 500 行軟上限下面。之後每加一個功能都要趕著拆檔，容易依行數而不是依職責拆。
3. **測試輸出讓人誤會**：跑測試時會印出「已開啟 Chrome，請在視窗中親自登入 Google」，看起來像真的開了瀏覽器。
4. **UI 問題多半在實際操作時才被發現**（ISSUE-074／076／077），需要把 SPEC-010 八階段在隔離環境實際走一輪，發現的問題當場修好。

## 2. 使用情境

- 使用者每天開網頁研讀；課程名稱、講次主題、筆記內容都來自 PDF 與 Gemini Notebook，可能含有 `'`、`"`、`<` 等字元。
- 開發者（Claude Code／Antigravity）之後加功能，打開檔案時要有空間，不必先拆檔。
- 開發者跑 `agentctl check`，要能一眼看出測試有沒有真的開外部程式。

## 3. 需求

- **必須 (Must)**：
  - **R1 事件改成資料屬性**：`index.html` 與所有 `static/*.js` 產生的 HTML 不再有 `on<事件>=` 屬性，改用 `data-on-click`／`data-on-change`／`data-on-input`／`data-on-keydown`／`data-on-submit`。新檔 `studio-actions.js` 用事件委派讀取這些屬性，只解析受限語法：`函式名(參數…)`，可用 `;` 接多個；參數只能是字串、數字、`true`／`false`／`null`、陣列、物件字面值、`this`、`this.value`／`this.checked`／`this.dataset.x`、`event`；另外只認 `event.stopPropagation()`、`event.preventDefault()`。**不使用 `eval` 或 `new Function`。**
  - **R2 只能呼叫自己的函式**：被呼叫的必須是全域的 `function`，而且不是瀏覽器內建的（內建函式的原始碼是 `[native code]`，例如 `eval`、`fetch`、`setTimeout`、`alert`、`open`），否則不執行，只在主控台警告。找不到函式時同樣警告並略過，取代原本的 `if (typeof f === 'function')`。
  - **R3 按鍵篩選**：`data-on-key="Enter"` 只在按 Enter 時觸發；`Mod+Enter` 表示 ⌘／Ctrl＋Enter。
  - **R4 head 的 inline script 移到檔案**：配色和深淺模式的初始化移到 `studio-boot.js`，仍然在 `<head>` 同步載入，避免畫面閃一下。
  - **R5 主畫面 CSP 拿掉 `script-src 'unsafe-inline'`**。`style-src 'unsafe-inline'` 保留，因為 inline `style=` 只影響外觀，不能執行程式（記在 ADR-013）。
  - **R6 產出文件另給 CSP**：程式產生的獨立 HTML（`/api/artifacts/{code}/view/…` 的心智圖與報告、下載後 inline 開啟的 `.html` 測驗或心智圖）本來就含 inline script，要能離線單獨開啟。這些回應改帶自己的 `ARTIFACT_DOCUMENT_CSP`（允許 inline script，但 `connect-src 'self'`、`form-action 'none'`、`object-src 'none'`），不套用主畫面的嚴格 CSP。學習網頁維持 ADR-016 的沙箱 CSP。
  - **R7 防回歸**：測試掃描 `index.html` 與 `static/*.js`（不含 `vendor/`），只要出現 `on<事件>=` 屬性或 inline `<script>` 就失敗；每個 `data-on-*` 呼叫的函式名都必須在 `static/*.js` 裡以 `function 名稱` 定義。
  - **R8 檔案留出空間**：`src/`（不含 `vendor/`）裡超過 450 行的檔案，依職責拆成子模組，讓每個檔案都在 450 行以下（離 500 行軟上限至少留 50 行）。拆檔照 ADR-008「依職責拆分」，名稱要說明職責，不用 `_part2`、`_extras`、`_more` 這種名字。對外 import 路徑不變（原模組 re-export），HTTP／MCP 介面不變。
  - **R9 自動提醒**：`code-review-guard` 的檔案行數警告維持 500／800；另在 `PROJECT_RULES.md` 加一條：新功能讓檔案超過 450 行時，就依職責拆分。
  - **R10 測試輸出**：`login` 指令的提示只在真的開啟 Chrome 時才印出；測試替身不開瀏覽器時不印「已開啟 Chrome」。
  - **R11 UI/UX 實際走一輪**：在隔離環境（暫存資料夾的資料庫複本、8770、`auto_start_queue=False`、空的 `notebooklm_home`）用 App 內建瀏覽器依 SPEC-010 走一輪：研讀總覽 → 研讀工作室（12 張工具卡）→ 弱點複習 → 文獻 → 筆記生成 → 批次排程（加課精靈）→ 學習紀錄 → 設計與自訂，並在手機寬度（375px）再看一次。全程主控台 0 個錯誤（包括 CSP 違規），沒有 4xx／5xx（刻意測錯誤的情況除外）。發現的問題當場修好，記成 known-issue，結果寫回 TASK-036 #15。
- **可選 (Nice to have)**：
  - 主畫面的 `style=` 也逐步移到 class，之後就可以拿掉 `style-src 'unsafe-inline'`。
- **不做 (Out of scope)**：
  - 不換掉 notebooklm-py（ADR-001 為 Accepted，要換需要使用者另外決定）。
  - 不改前端框架、不引入打包工具（維持 ADR-008 的多個靜態檔）。
  - 真正耗額度的產出（TASK-036 #12、#13）仍留給使用者。

## 4. 介面 / API

- HTML：`<button data-on-click="go('queue')">`、`<input data-on-keydown="applyNotesSearch()" data-on-key="Enter">`。
- HTTP 標頭：主畫面與一般 API 的 `Content-Security-Policy` 中 `script-src 'self'`；`/api/artifacts/{code}/view/*` 與 inline `.html` 產出用 `ARTIFACT_DOCUMENT_CSP`。
- HTTP／MCP 路由與工具：不變。

## 5. 驗收標準（Given / When / Then）

- [x] **S1**：Given 主畫面，When 讀取 `GET /` 的 `Content-Security-Policy`，Then `script-src` 只有 `'self'`，沒有 `'unsafe-inline'`。
- [x] **S2**：Given `index.html` 與 `static/*.js`，When 掃描 `on<事件>=` 屬性與 inline `<script>`，Then 一個都沒有。
- [x] **S3**：Given 每個 `data-on-*`，When 取出呼叫的函式名，Then 每個都在 `static/*.js` 以 `function 名稱` 定義。
- [x] **S4**：Given 一個按鈕 `data-on-click="eval('1')"` 或 `fetch('/x')`，When 點擊，Then 不執行、主控台警告。
- [x] **S5**：Given 課程名稱含 `'); alert(1); ('`，When 產生的按鈕被點擊，Then 只把它當字串參數傳給函式，不執行 `alert`。
- [x] **S6**：Given `/api/artifacts/{code}/view/<心智圖>.json`，When 讀取標頭，Then 是 `ARTIFACT_DOCUMENT_CSP`，心智圖的 inline script 能正常執行。
- [x] **S7**：Given `src/`（不含 vendor），When 計算每個檔案行數，Then 都不超過 450 行；`agentctl check` 與 643+ 個測試通過。
- [x] **S8**：Given `login` 的測試替身，When 跑測試，Then 輸出沒有「已開啟 Chrome」。
- [x] **S9**：Given 隔離環境的 8770 伺服器，When 依 R11 走完八個頁面與手機寬度，Then 主控台 0 錯誤（含 CSP 違規）、沒有非預期的 4xx／5xx，所有按鈕都有反應。

## 6. 驗收紀錄（2026-12-01，Claude Code）

- **S1–S6、S8**：`tests/test_strict_csp.py`（13 項，含以 Node 執行解析器：注入字串只當參數、`eval`／運算式／成員呼叫一律拒絕）、`tests/test_dummy_user_simulation.py`（心智圖檢視回應帶 `ARTIFACT_DOCUMENT_CSP`）、`tests/test_notebook_chrome_login.py`（「正在開啟 Chrome」）。測試指令改為 `unittest discover -b`，測試輸出只在失敗時印出。
- **S7**：`src/`（不含 vendor）所有 `.py`／`.js` ≤ 450 行（原本 45 個檔案 451–499 行）。Python 用函式搬移、mixin（`if TYPE_CHECKING:` 宣告共用屬性）與 Protocol 組合拆分，原模組保留對外 import；新 HTTP router 兩個（`course_identity`、`remote_artifacts`），operation_id 不變。心智圖檢視器的 JS 從 Python 字串移到 `mindmap_layout.js`＋`mindmap_viewer.js`（補 JSDoc、`render` 拆成小函式，行為不變；移除兩個沒用到的 `layoutTree`、`PALETTE`）。`agentctl check`：ruff、mypy（268 檔）、alembic 無變更、Code Review Guard 只剩「刪除註解」警告——實際比對刪除的 1017 行註解有 1006 行原樣移到新檔，其餘 11 行是刻意改寫或更新說明，已回報 TEMPLATE_FEEDBACK。全部 660 項測試通過。
- **S9**：隔離環境（暫存資料夾、資料庫與 study 以 APFS clone 複製、8770、佇列與監看關閉、空的 notebooklm_home）實際操作：7 個頁面、研讀工作室 12 張工具卡、心智圖（展開、三種版面、大綱）、測驗作答→交卷→只重做錯題→整份重做、批次排程課程詳情與 5 個對話框、加入課程精靈（步驟與上一層）、⌘J 抽屜與 Esc、家教 ⌘Enter／搜尋 Enter 按鍵篩選、閱讀器書籤、遮蔽選項、學習紀錄登錄按鈕（含 `'`、`"`、`<` 的課號）；375px 手機寬度 7 頁皆無橫向溢出。全程 CSP 違規 0、頁面錯誤 0、所有 `data-on-*` 都解析成功並指向存在的函式（最多一次 1543 個）、伺服器 log 無錯誤。
- **走查發現並修正**：①加入課程精靈的資料夾選擇器在 macOS 隱私權詢問時卡住且沒有提示（ISSUE-079）；②「登錄本學期所有未登錄課程」按鈕遇到含 `'` 的課號失效（ISSUE-080，舊問題）；③研讀總覽在還沒有課程時只有文字、沒有下一步按鈕——加上「加入第一門課」（`tests/test_overview_empty_state.py`）。
- **仍需使用者**：TASK-036 #15 中「真實產生產出」那段（耗額度，與 #13 一起做）。

## 7. 未決問題

- 無（notebooklm-py 是否自建，另外在對話中分析，不在本規格範圍）。

## 相關文件

- [SPEC-031](031-multi-role-optimization.md)
- [SPEC-032](032-strict-review-hardening.md)
