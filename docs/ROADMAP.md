# 待辦與待驗收（ROADMAP）

> 這份清單在私人開發 repo 與公開版（gemini-notebook-study-studio）**都有**，所以只寫去識別化的內容：
> 不寫真實課程、姓名或帳號。實際的課程細節只記在私人 repo 的任務卡。
> Agent 開工時先讀這份；使用者問「還有什麼要做」時，連同「待你測試」一起提醒。

最後更新：2026-12-23（v0.2.0，TASK-002 第 1～3 段）

## 怎麼改這份文件（每個 Agent 都要遵守）

- **固定編號**：待辦用 `R-NN`，待你測試用 `#NN`；編號永不重用，其他文件用編號引用。
- **不刪除，只改狀態**。狀態只有：待辦、進行中、✅ 完成、⏸ 暫停、✖ 放棄、↪ 被取代。放棄要寫日期、誰決定、原因；被取代要寫取代它的編號或 ADR，原文保留。
- **結束的項目搬到第 7 節「已結束」**（過一個版本後搬），不從文件消失。
- **只改要改的那一列**，不要整份重寫；要大改結構先問使用者。
- **改用新方法時**：先寫新的 ADR（標「取代 ADR-xxx」），再把這裡引用舊決策的項目標成「↪ 被取代」。
- **類別**：「核心」是任何完整專案都該有的能力；「附加」是只屬於這個專案的功能。兩種都要記。
- **和其他文件聯動**：ADR 裡延後、可選、待決定的事，未解決（🔴）的 ISSUE，規格的未決問題，都要在這裡有項目，來源欄寫編號；已規避（🟡）的 ISSUE 放第 4 節；ISSUE 與 ADR 的狀態以它們自己的檔案為準，這裡只放編號與連結。
- 規則來源：`docs/TEMPLATE_FEEDBACK.md` B21、B23、B24、B25。

## 1. 發版門檻

- ✅ v0.2 門檻（第 3 節 #12、#13、#15 通過）已達成，**v0.2.0 已於 2026-12-14 發布**（GitHub Release 與標籤已推送）。
- 下一版的門檻：尚未決定，依第 5 節排入的項目決定。
- 發版：執行 `python3 scripts/agentctl.py finish --tag --bump patch`，經使用者同意後推送 `main` 與標籤（`git push origin main --follow-tags`），再用 `python3 scripts/release_tag.py notes vX.Y.Z > notes.md && gh release create vX.Y.Z --notes-file notes.md` 建立 GitHub Release（詳見 ADR-027）。

## 2. 暫停中的功能（使用者決定，等使用者說要做再開始）

| 項目 | 類別 | 狀態 | 說明 | 規格 |
|---|---|---|---|---|
| 只記錄的課程連結既有 Gemini Notebook | 附加 | ⏸ 暫停（2026-11-25，耗額度與 token） | 已有筆記本但只登記紀錄的課程，依檔名對上既有來源（不重新上傳），之後就能產生學習網頁等新產出 | [SPEC-024](specs/024-link-record-only-course-to-existing-notebook.md) |
| 整本書的學習網頁（B 版） | 附加 | ✅ 2026-12-14 | 每講（A 版）與整本書版本（`course_learning_site`）皆已於真實帳號生成並於研讀工作室實機驗收通過 | [SPEC-026](specs/026-pending-acceptance-and-manual-tests.md) A1、[SPEC-021](specs/021-learning-site-artifacts.md) |
| 講次同時用講義與課本章節（「both」） | 附加 | 可選，未排入 | 只在需要時另開規格 | [SPEC-025](specs/025-robustness-backlog.md) R4 |
| R-16 | 維運 | 更新到 v3.17.4 後 agentctl check 未通過：docs links（約 19 份已根治的 ISSUE 沒寫或寫錯回歸測試）、docs lint（design-psychology-master 的 SKILL.md 108 行，上限 60）、spec trace（SPEC-030、SPEC-031 場景沒有測試）、code-review-guard 321 項（Raises 110、Except 66、Transaction 59、AtomicWrite 45、Size 18、Params 15、PathTraversal 6、McpConfirm 1、Config 1）、lint、typecheck。**2026-12-23 TASK-002 進度**：`agentctl check` 13 項全部通過（docs lint、docs links 0 項必須修、spec trace、lint、typecheck、code-review-guard 無 CRITICAL）；PathTraversal 6、McpConfirm 1、空 except 8、超長函式 6 已修。剩 IMPORTANT 警告約 570 項（Size 300+、Raises 110、Transaction 59、Except 56、AtomicWrite 46、Params 15），`warnings_fail` 未開，CI 不擋；要清零另開工作 | 進行中（CRITICAL 已清零） | update_all v3.17.4 | |
| R-21 | 維運 | 更新到 v3.26.1 後 agentctl check 未通過（專案自己的程式）：kickoff：❌ kickoff：還沒有啟動計畫（SPEC-023、ADR-024）。執行 python3 scripts/agentctl.py plan "<專案名> 啟動計畫" --kickoff，從全部角色寫現況診斷與要求，再請使用者確認 | 被取代 | update_all v3.26.1 | 被 R-22 取代（update_all v3.26.2） |
| R-22 | 維運 | 更新到 v3.26.2 後 agentctl check 未通過（專案自己的程式）：kickoff：❌ kickoff：還沒有啟動計畫（RULE-CORE-016）。執行 python3 scripts/agentctl.py plan "<專案名> 啟動計畫" --kickoff，從全部角色寫現況診斷與要求，再請使用者確認 | 待辦 | update_all v3.26.2 | |

## 3. 待你測試（需要使用者本人：真實帳號、手機、額度或外部 App）

| # | 項目 | 狀態 | 你要做的 | 達標條件 |
|---|---|---|---|---|
| 5 | Obsidian 標籤 | ⏳ 可以測了（#6 已有問答筆記） | 用 Obsidian 開 `study/<學期>/<課程>/03 Notes/QA_Notes/` | 側欄標籤樹出現 `#課程/…`、`#掌握度/…` |
| 6 | 問答抽屜實際提問 | ✅ 2026-12-13 | 研讀工作室按 ⌘J 問一個簡單問題 → 存成問答筆記 → 展開大頁（含停止中斷功能與 SPEC-041 iCloud Obsidian 同步） | 已實測取得回答、存檔至 `03 Notes/QA_Notes/` 並成功同步 Obsidian（大頁篩選與 `#` 標籤樹可再隨時檢視） |
| 7 | Open WebUI | ✅ 2026-12-13 | Open WebUI →「設定 → 工具」新增 OpenAPI 伺服器 `http://127.0.0.1:8778/openapi-study.json`，對話中問「某門課做到哪了」 | 已以 `gemma4:latest` 實測呼叫 `list_courses` 通過 |
| 12 | 多資料夾上傳 | ✅ 2026-12-14 | 加 2 門課並開始生成 | 已建立 2 本筆記本、13 + 18 講 PDF 全數上傳就緒，重新掃描回傳 0 筆新工作不重複上傳 |
| 13 | 真實產出與 v2 | ✅ 2026-12-14 | 一講跑完整產出，再按一次「重新生成」 | 已完成測驗、閃卡、語音摘要、心智圖等真實產出，重新生成保留 v1 並新增 `_v2` |
| 15 | 八階段走一輪 | ✅ 2026-12-14 | 和 #13 一起做（介面部分已在隔離環境走完） | 瀏覽器實機走完總覽、批次、工作室（報告／測驗作答／閃卡評分／心智圖／語音播放／學習網頁）、弱點複習與問答，全程 0 console/4xx/5xx 錯誤 |
| 16 | 舊學期課程 | ✅ 2026-12-13 | 把以前學期的課程資料夾複製到 `study/<學期>/` 後告訴 Agent | 依學期登錄、0 筆新工作、33 項既有產出收編並可開啟 |
| 22 | 手機登入與撤銷 | ✅ 2026-12-13 | 手機經 Tailscale 登入（含帳密表單／`?token=`）；在 Mac「設計與自訂 → 遠端裝置」撤銷 | 清單出現手機；撤銷後無法進入，其他裝置照常（SPEC-039） |
| 23 | iPhone 離線 | ✅ 2026-12-13 | 經 `tailscale serve`（https）開過講義與測驗後開飛航模式再開 | 頁面與看過的講義、測驗可快速離線打開 |
| 24 | 功能使用檢討 | ⏳ 2026-12-30 | 到期時由 Agent 執行 `uv run python scripts/usage_review.py --days 28` | 使用者決定哪些功能留、合併或移除 |
| 25 | 別人分享的筆記本匯入 | ⏳ 待測（2026-12-14 新增，來源：期末簡報 p.14「實際匯入還要測試」） | 請別人分享一本 Gemini Notebook 給你，在網頁的反向匯入清單找到它並匯入 | 分享的筆記本出現在清單，匯入後成為課程、產出可開啟 |

規則：Agent 能自己驗證的（隔離環境、腳本、瀏覽器）直接驗證；只有上表這類需要使用者本人的才列在這裡。使用者回報後由 Agent 判定是否達標並更新狀態。

## 4. 要持續觀察的已知問題（根因在外部，只能規避）

| 問題 | 為什麼還開著 | 何時要回頭看 |
|---|---|---|
| [ISSUE-042](known-issues/042-literature-openalex-wrong-paper.md) OpenAlex 開放取用連結可能指到別篇 | 外部資料品質 | 文獻下載後標題比對失敗變多時 |
| [ISSUE-070](known-issues/070-notebooklm-py-rejects-html-download.md) notebooklm-py 拒絕下載 HTML | 上游套件行為 | 升級 notebooklm-py 時（PROJECT_RULES「升級 notebooklm-py」清單） |
| [ISSUE-071](known-issues/071-site-rename-becomes-filename.md) 學習網頁改名變成檔名 | Gemini Notebook 端行為 | 同上 |
| [ISSUE-107](known-issues/107-playwright-cdp-stalls-gemini-process-session.md) Playwright 接上 Chrome 後 Gemini 網頁版靜默停滯 | 外部網站的反自動化行為；改用自寫 CDP 後減少，但根因只做過單次實測 | Gemini 網頁版再次出現送出後不回應時；TASK-002 第 4 段的 ADR 決定後 |

## 5. 接下來的工作（2026-12-14 盤點，全部尚未排入，由使用者決定順序）

| 編號 | 項目 | 類別 | 狀態 | 說明 | 來源 |
|---|---|---|---|---|---|
| R-01 | 執行狀態即時看得到 | 核心 | 待辦 | 長工作回報階段、進度與心跳；網頁（SSE 即時推送）與終端機（`logs -f`）即時顯示進度與 log；依心跳、進度、重複訊息自動判斷處理中／疑似迴圈／沒有反應；所有重試與輪詢有上限 | TEMPLATE_FEEDBACK C17 |
| R-02 | 存取模式明確化，登入密碼改雜湊 | 核心 | 待辦 | 用 `ACCESS_MODE`（open／token／login）取代「有沒有設定某些鍵」；`HTTP_LOGIN_PASSWORD` 目前在 `.env` 明文比對，改成雜湊 | TEMPLATE_FEEDBACK E14、E8 A04 |
| R-03 | 學期、課號格式與分類名稱可設定 | 核心 | 待辦 | 學期格式目前寫死為「數字-數字」（`TERM_PATTERN`），課號格式依本校；分類名稱只能用 `.env` 的 `STUDY_CATEGORIES` 改，網頁不能改。要給別人用時必須能設定 | 期末簡報 p.36 |
| R-04 | 跨平台說明與支援範圍 | 核心 | 待辦 | Windows 沒有 App、通知、開機啟動；README 寫清楚哪些只支援 macOS，網頁本身跨平台 | 期末簡報 p.36 |
| R-05 | 實作計畫與 walkthrough 進 repo | 核心 | 待辦 | 新增 `docs/plans/PLAN-NNN/`，每版一檔、附心智圖；walkthrough 當驗收紀錄 | TEMPLATE_FEEDBACK B19 |
| R-06 | 推送後自動等 CI 結果 | 核心 | 待辦 | 推送後自動執行 `scripts/ci_status.py --wait`，紅燈就提示；CI 紅燈曾兩次沒人看 | TEMPLATE_FEEDBACK F3、期末簡報 p.37 |
| R-07 | OWASP 與 Twelve-Factor 對照填進 ARCHITECTURE.md | 核心 | 待辦 | 依 TEMPLATE_FEEDBACK 的完整規則逐條填做法與缺口 | TEMPLATE_FEEDBACK E8、E9 |
| R-08 | 母版採用 TEMPLATE_FEEDBACK 後同步 | 核心 | 待辦（等母版） | 母版更新（graphify 查詢規則、ROADMAP 自動維護、新規範文件等）後執行 `agentctl update` | TEMPLATE_FEEDBACK B17、B18、B23 |
| R-09 | 本機模型批改簡答題 | 附加 | 待辦 | 期中提出、尚未做；目前測驗仍是選擇題，本機模型只用在改寫筆記提示詞 | 期末簡報 p.14 |
| R-10 | 全班錯題統計 | 附加 | 待辦 | 已能匯出／匯入整包資料，「全班錯題統計」尚未做 | 期末簡報 p.14 |
| R-12 | 修復紀錄系統的聯動 | 核心 | 待辦 | 42 個 TASK 引用指向已封存私人 repo 的任務卡，且公開 repo 的 TASK-001 與私人 repo 的 TASK-001 是不同的事；ADR、ISSUE 連到規格的反向連結很少。依 TEMPLATE_FEEDBACK B25 的聯動表補連結、處理跨 repo 編號 | TEMPLATE_FEEDBACK B25（2026-12-14 量測） |
| R-13 | 把新裝的測試工具接進測試與 CI | 核心 | 待辦 | 2026-12-14 已安裝 time-machine、respx、hypothesis、schemathesis、locust、bandit、pip-licenses、axe-playwright-python（semgrep 用 `uvx`）；還要寫進測試（hypothesis 測課程代碼與路徑解析、schemathesis 跑 OpenAPI、e2e 加 axe）與 CI（bandit、pip-licenses）；2026-12-14 使用者選擇選用工具全部安裝：pytest、mutmut、pytest-benchmark、pytest-bdd、vcrpy（uv）、Lighthouse（pnpm）、k6 與 OWASP ZAP（含 Java，`scripts/test_tools.py` 下載到 `.tools/`）；待做的是把它們寫進測試與 CI | TEMPLATE_FEEDBACK F10、A4 |
| R-14 | log 符合 OWASP 規格並內建查詢工具 | 核心 | 待辦 | 現況：純文字格式、只保留約 11 天、部分錯誤訊息是空的、141 個 traceback 沒有分組、安全事件沒有統一名稱、使用者字串可造成 log injection。要做：結構化 `app.jsonl`、`audit.jsonl`、OWASP 事件名稱、中央遮蔽與轉義、依時間保存、`logs query／timeline／errors／stats／security` 與網頁「紀錄」頁 | TEMPLATE_FEEDBACK C17「log 規格」、E8 A09；[ISSUE-109](known-issues/109-log-line-injection.md)（log injection，已重現、未修正） |
| R-15 | 推送前掃描秘密與個資，清除已公開的真實課程資料 | 核心 | 進行中 | 2026-12-14 掃描：秘密、真實 email、姓名、學號都是 0；commit email 都是 GitHub noreply。✅ 2026-12-14 使用者決定「換成虛構值」：疑似真實的課號與課名（3 個測試檔、2 個程式註解）改成 `CP91001`／範例研究法與 `CP90000`／細胞生理學，學校縮寫與網域改成 the library／`example.edu`，圖書館 EBSCO 代碼改成讀 `.env`；855 個測試通過。**不改寫 git 歷史**（使用者決定），舊值仍在歷史裡。待做：pre-push 範圍掃描與 email 允許清單、本機 denylist、CI 加 gitleaks。⏸ 暫不處理（2026-12-14 使用者決定「先不用」）：`CP90210`（CHANGELOG、README、ISSUE-068／069 等，疑似由真實課號換一個數字而來）與「研究方法概論」「生物統計學」等課名（ISSUE、ADR、README、提示詞範本）維持原樣，使用者說要做時再換 | TEMPLATE_FEEDBACK E15、ADR-027、ADR-013；[ISSUE-108](known-issues/108-real-identifiers-in-tests-and-comments.md)（已規避，防回歸檢查完成後改已根治） |
| R-17 | 補跑 2026-12-14～23「回饋母版」對話的收尾（TASK-002 收工時一併完成：docs check 0 項必須修，closeout 產生對話紀錄與交接） | 核心 | 完成（2026-12-23） | 2026-12-23 收工時 `agentctl closeout` 在文件聯動檢查中止：18 項「必須修」全部是舊 ISSUE（037～099）的防回歸測試沒寫或找不到，即 R-16、TASK-002 的範圍，這次的 ISSUE-108～110 沒有被列入。使用者決定先用 `agentctl commit --push` 推送這次的檔案，**沒有產生**對話紀錄（`.agents/conversations/`）與交接看板更新。R-16 修完、`agentctl docs check` 沒有「必須修」後，在新對話補跑 closeout（目標、決策、錯誤根因、使用者習慣、下一步見 commit 訊息與 TEMPLATE_FEEDBACK），並補完摘要的 TODO 欄位 | R-16、TASK-002；ISSUE-108、109、110 |
| R-18 | Pillow 中度風險漏洞（Dependabot #4） | 核心 | 已規避（CI 暫時忽略，等上游修正版） | 2026-12-23 推送時 GitHub 回報：Pillow（`uv.lock`，執行期依賴）ImageMath 整數除法與取餘數可能觸發硬體例外，影響 ≤ 13.0.0，目前沒有修正版本（警示建立於 2026-12-22，非本次改動造成）。專案 `src/` 沒有直接使用 `ImageMath`（2026-12-23 搜尋 0 處），實際風險較低。要做：確認依賴套件是否間接使用；上游出修正版後升級並跑 `pip-audit`。2026-12-23 複查：Pillow 13.0.0 仍是最新版、上游無修正版（`uv lock --upgrade-package pillow` 無變化）；`src/` 與唯一間接使用者 reportlab 都沒有 `ImageMath`；`pip-audit` 回報無已知漏洞（該 GHSA 尚未進 PyPI 資料庫）。2026-12-23 GitHub 的 pip-audit 開始回報 `CVE-2026-137940`（修正版本：無），CI 與 Pages 失敗；使用者同意在兩個 workflow 的 `pip-audit` 加 `--ignore-vuln CVE-2026-137940`（註解寫明原因）。**上游出修正版後：升級 Pillow、刪掉這個 `--ignore-vuln`** | GitHub Dependabot alert #4；TEMPLATE_FEEDBACK E7 |
| R-11 | 筆記生成「階段三」的品質檢查與排版 | 附加 | 待辦（延後） | 流程圖語法與 Mermaid 檢查、佔位字（待補充／TODO）檢查、模組密度與字數檢查、向量排版引擎；單章 PDF 匯出已由 SPEC-043 完成，這項只剩檢查與排版引擎 | [ADR-012](adr/012-note-studio-phase1-markdown-pipeline.md) §5、[SPEC-013](specs/013-note-studio-markdown-notes.md) 未決問題 |
| R-19 | Gemini 網頁版筆記生成的根因修正 | 附加 | 進行中 | 2026-12-23 從 Antigravity 兩次對話整理出的程式根因：回覆在生成結束前被讀走、用系統剪貼簿讀回覆、選擇器與模型名稱寫死、固定逾時且沒有單步重試（批次還保留視窗 180 秒）、假驅動涵蓋不到真實行為。是否全面改用真實 Chrome＋CDP 另寫 ADR 由使用者決定（TASK-002 第 4 段）。2026-12-23 已修：讀回覆完成判斷與剪貼簿比對（ISSUE-111／112 已規避，待實機連續兩次成功）、批次關分頁（ISSUE-114 部分）、上傳逾時報錯（ISSUE-119）、CDP 層邊界問題（ISSUE-120、121）。接上層取捨見 ADR-030（Proposed，待使用者決定）；剩選擇器覆寫與 README_FOR_AGENTS（ISSUE-113）、逾時設定化與單步重試（ISSUE-114） | [ISSUE-111](known-issues/111-gemini-reply-read-before-generation-ends.md)、[ISSUE-112](known-issues/112-gemini-reply-read-via-system-clipboard.md)、[ISSUE-113](known-issues/113-gemini-selectors-and-model-names-hardcoded.md)、[ISSUE-114](known-issues/114-gemini-fixed-timeout-no-step-retry-window-hold.md)、[ISSUE-115](known-issues/115-gemini-tests-fake-driver-misses-real-behavior.md)、[ISSUE-116](known-issues/116-gemini-fixes-target-symptoms-not-causes.md)、TASK-002 |
| R-20 | 重啟正式服務不再留下重複產出 | 核心 | 待辦 | 送出生成後立刻記下遠端 artifact_id，重啟恢復時先比對遠端再決定是否重送；加「重啟前檢查」工具（正式服務有 running 工作時拒絕）。規則已寫進 PROJECT_RULES「重啟正式服務前」 | [ISSUE-117](known-issues/117-agent-restarts-live-server-mid-batch.md)、TEMPLATE_FEEDBACK B28 |

## 6. 技術債（只減不增，見 `tests/test_debt_ceilings.py`）

- mixin 0 個（已於 SPEC-037 歸零）、services 層 `except Exception` 34 處、未型別腳本的型別提示 0 個（已於 SPEC-037 歸零）：重構相關檔案時順手降低 `except Exception` 上限。

## 7. 已結束（完成、放棄、被取代；只搬不刪）

> 上面表格中標 ✅ 的項目，在下一版（v0.2.0 之後的第一個版本）發布時搬到這裡，保留原文與結束日期。

| 項目 | 結果 | 結束日期 | 原因 | 來源 |
|---|---|---|---|---|
| 本機安全「方案 B」全面改寫（移除 inline handler、嚴格 CSP、HTTP token） | ✅ 完成 | 2026-12-02 | ADR-013 當時列為後續可選強化；之後由 ADR-019（`script-src 'self'`）、ADR-021（`style-src 'self'`、遠端 token）、ADR-023（裝置 session）完成 | [ADR-013](adr/013-local-security-model.md) §2 |
| 停用或刪除 `scripts/publish_public.py` | ✅ 不需處理 | 2026-12-14 確認 | ADR-027 寫「待使用者決定」；這支腳本只在私人 repo（已封存），公開 repo 不存在，改在公開 repo 開發後已不使用 | [ADR-027](adr/027-develop-in-public-repo.md) §3 |
