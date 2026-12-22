# 需求與規格 (Specs)

一個功能一份規格，先寫規格再實作；實作時在任務卡與 commit 中引用規格檔名。

- 新增：複製 [`_TEMPLATE.md`](_TEMPLATE.md) 為 `NNN-<slug>.md`（例如 `001-login-api.md`），並在下表加一列。

> 命名規則：`_TEMPLATE.md` 是新增紀錄時要照著寫的範本；紀錄檔命名為 `NNN-<slug>.md`。整個專案只有根目錄一份 `README.md`。

## 規格清單

| 規格 | 狀態 | 說明 | 實作對應 |
|---|---|---|---|
| [001-batch-generation](001-batch-generation.md) | Implemented | 資料夾 → notebook、每份 PDF 複習包、產出組合、命名、佇列與每日上限 | TASK-002, TASK-004 |
| [002-export-downloads](002-export-downloads.md) | Implemented | 下載與轉檔（quiz / mind map / flashcards / pdf）＋技術驗證 | TASK-001, TASK-003 |
| [003-web-and-ai-tools](003-web-and-ai-tools.md) | Implemented | 本機網頁、OpenAPI（Open WebUI）、MCP 工具 | TASK-005 |
| [004-phase2-self-test](004-phase2-self-test.md) | Implemented | 第二階段：學生研讀工作台、錯題本、3D卡牌、語音導讀與 Anki 間隔重複匯出 | TASK-007, ADR-003 |
| [005-generation-options-and-versions](005-generation-options-and-versions.md) | Implemented | 產出參數設定、重新生成版本、命名說明與網頁進度 | TASK-009, ADR-005 |
| [006-per-artifact-settings](006-per-artifact-settings.md) | Implemented | 每一項產出各自的生成設定（題型、題量、難度…），三層設定合併 | TASK-009, ADR-005 |
| [007-student-experience](007-student-experience.md) | Implemented | 學生學習體驗：今天、交卷回饋、間隔複習、模擬考、解釋、介面 | TASK-009 |
| [008-learning-aids](008-learning-aids.md) | Implemented | 學習輔助：課件重點標示、遺忘曲線記憶強度、信心評分、混合複習、家教、番茄鐘 | TASK-009, ADR-006 |
| [009-study-studio-ui-redesign](009-study-studio-ui-redesign.md) | Implemented | 研讀工作室與學生工作台介面重構（v05）：側欄四頁、真實音檔唱盤與迷你播放器、免分頁工作台、配色與自訂、全設備 RWD | TASK-011, ADR-007, ADR-008 |
| [010-user-end-to-end-workflow](010-user-end-to-end-workflow.md) | Implemented | 使用者端到端完整工作流程規格書：從建立課程、設定、排程產出到研讀與下載之各步驟細緻操作與判定流程 | TASK-010 ~ TASK-017 |
| [011-notebook-qa-notes-and-tag-system](011-notebook-qa-notes-and-tag-system.md) | Implemented | Gemini Notebook 探索提問、問答筆記庫與階層標籤系統（隨身抽屜、大頁面、格式化總結、來源回灌與測驗整合） | TASK-024, ADR-010 |
| [012-literature-fetch-and-study-hierarchy](012-literature-fetch-and-study-hierarchy.md) | Implemented | 整合 literature-fetch 文獻下載與統一學習目錄結構（`<學年>-<學期>/<科目>/<分類>`） | TASK-025, ADR-011 |
| [013-note-studio-markdown-notes](013-note-studio-markdown-notes.md) | Implemented | note-studio 模組化學習筆記：7 模組提示詞、雙後端生成、單章 `.md` 縫合、推回來源與舊筆記匯入 | TASK-026, TASK-027, ADR-012 |
| [014-study-library-and-learning-record](014-study-library-and-learning-record.md) | Implemented | 學習資料庫統一與完整學習紀錄：學期＋課號身分、複數分類與別名、scratch 歸檔、課程封存與安全改碼、跨學期紀錄匯出 | TASK-035, ADR-014 |
| [015-adopt-existing-outputs](015-adopt-existing-outputs.md) | Implemented | 從既有 `03 Notes/NotebookLM/` 產出檔建立 `done` 產出紀錄（重用既有命名規則、預設 dry-run、三入口、不動檔不連網） | SPEC-014 Q6 |
| [016-study-library-web-management](016-study-library-web-management.md) | Implemented | 學習資料夾網頁管理：學習紀錄頁登錄舊課（record-only＋封存）、非標準資料夾手動登錄、scratch 歸檔／撤銷歸檔、修改課程顯示名稱（HTTP／MCP／網頁） | TASK-039, TASK-038 |
| [017-notes-files-notifications-versions-backups](017-notes-files-notifications-versions-backups.md) | Implemented | NoteStudio 其他筆記檔瀏覽、課程全部產出完成 macOS 通知、`_vN` 多版本產出納管、資料庫備份整理（移到 deleted/，不刪除） | TASK-038 |
| [018-textbook-split-and-lecture-source](018-textbook-split-and-lecture-source.md) | Implemented | 課本依書籤切割成章節 PDF（pypdf，移植 literature-parser）、`02 Handouts` 為空時以 `.textbook.json` 標記的章節資料夾為講次、把誤放講義資料夾的章節搬到 `01 Materials/<課本>/`（保留講次編號與來源） | TASK-037 |
| [019-web-gap-fill-profile-resume-retention](019-web-gap-fill-profile-resume-retention.md) | Implemented | 網頁補齊：課程「變更產出模式…」、筆記生成「繼續」、Gemini 憑證保留天數；無效產出模式回 422 | 網頁整合盤點 |
| [020-textbook-detect-note-schedule-quota-resume](020-textbook-detect-note-schedule-quota-resume.md) | Implemented | 課本放進 01 Materials 自動偵測並提示切割、Gemini 筆記背景排程（允許一次後依序生成）、Gemini 額度用完記下重置時間到點續跑、Gemini Notebook 佇列顯示預計繼續時間 | 使用者 2026-11-25 定案 |
| [021-learning-site-artifacts](021-learning-site-artifacts.md) | Implemented | 學習網頁產出：每講與整本書經 Gemini Notebook 對話「make me a site」產生、從 Studio（類型 10、text/html）下載、以沙箱 CSP 開啟並把作答進度存回研讀工作室（真實資料驗收待使用者同意） | TASK-040、ADR-016 |
| [022-real-chrome-sign-in-and-library-browser](022-real-chrome-sign-in-and-library-browser.md) | Implemented | Gemini Notebook 登入與文獻瀏覽器改用真的 Chrome（獨立資料夾＋CDP），不繞過機器人檢查 | TASK-042、ISSUE-043、ADR-017 |
| [023-retire-migrate-study-layout](023-retire-migrate-study-layout.md) | Implemented | 停用舊的 migrate-study-layout（HTTP 回 410、移除 MCP 工具與程式），改用 consolidate | TASK-043、ADR-018 |
| [024-link-record-only-course-to-existing-notebook](024-link-record-only-course-to-existing-notebook.md) | Draft | 只記錄的課程連結既有 Gemini Notebook（依檔名對來源、不重新上傳），以產生新產出；使用者決定暫停 | TASK-041 |
| [025-robustness-backlog](025-robustness-backlog.md) | Implemented | 穩定性待辦：筆記排程跨程序檔案鎖、notebooklm-py 升級把關、多本課本選資料夾、講次來源切換防護與「both」 | 盤點 2026-11-25 |
| [026-pending-acceptance-and-manual-tests](026-pending-acceptance-and-manual-tests.md) | Approved | 尚待驗收項目與使用者實機測試步驟（整本書學習網頁、課本切割、額度續跑、完成通知、TASK-036） | TASK-036、TASK-040 |
| [027-new-course-folders-and-textbook-watch](027-new-course-folders-and-textbook-watch.md) | Implemented | 偵測已建立但未加入的新課程資料夾（批次排程提示卡、HTTP、MCP）、加入時補建 01–05、watch 跟著課本章節（新章節加入講次不排程、整本課本只提示切割） | 使用者 2026-11-26 |
| [028-auto-detect-term-subjects-and-fill-folders](028-auto-detect-term-subjects-and-fill-folders.md) | Implemented | study/ 新資料夾自動判斷學期、列出科目（含沒有課號的資料夾，加入時填課號）、每 60 秒自動補齊 01–05（網頁伺服器與 watch） | 使用者 2026-11-26 |
| [029-background-watch-file-alerts-notifications](029-background-watch-file-alerts-notifications.md) | Implemented | 網頁伺服器內建監看（WATCH_IN_WEB）、講義遺失／更新提醒（卡片、HTTP、MCP）、文獻每分鐘自動加入、新資料夾／整本課本／講義問題的 macOS 通知（每項一次） | 使用者 2026-11-26 |
| [030-strict-csp-maintainability-and-ux-walkthrough](030-strict-csp-maintainability-and-ux-walkthrough.md) | Implemented | 主畫面 CSP 拿掉 script-src 'unsafe-inline'（inline 事件改 data-on-* 受限解析）、產出文件另給 CSP、超過 450 行的檔案依職責拆分、測試不印誤導訊息、隔離環境 UI/UX 走一輪 | 2026-12-01 審查 |
| [031-multi-role-optimization](031-multi-role-optimization.md) | Implemented | 多角色審查的 29 項優化：CI／Pages、WAL、端到端測試、覆蓋率、漏洞掃描、規格追蹤、統一錯誤與冪等鍵、Open WebUI 精簡 API、資料庫健康檢查、介面狀態、無障礙、模組化、無 inline style、離線、遠端 token、學習指標、使用統計、保留政策、匯出、統一排程、Media Session、術語表 | 2026-12-01 審查 |
| [032-strict-review-hardening](032-strict-review-hardening.md) | Implemented | 第三輪嚴格審查全部修正：CSRF、422 錯誤、token 遮蔽、檢查不碰真實資料庫、請求上限、冪等鍵綁內容、例外類型、中文錯誤、有資料的 e2e、安全測試、載入效能、型別、觸控區、對比、離線上限、MCP 精簡工具集、UTC、備份保留與異地備份、指標目標、功能盤點、舊規格追蹤、發版、CI | 2026-12-02 審查 |
| [033-fourth-review-fixes](033-fourth-review-fixes.md) | Implemented | 第四輪審查全部修正：CI 狀態只看目前分支、Dependabot 忽略大版本、發版延後狀態、本機日期倒數、文獻測試與個別覆蓋率、更多 e2e、還原流程、裝置 session 與錯誤次數限制、技術債上限、script 合併、功能檢討 | 2026-12-02 審查 |
| [034-fifth-review-fixes](034-fifth-review-fixes.md) | Implemented | 第五輪審查全部修正：測試不碰真實帳號與網路、CI 最小權限與 Actions 鎖 SHA、update.sh 依版本標籤、GitHub Release、裝置 session 期限與清除、回復演練、手機底部列捲動提示 | 2026-12-02 審查 |
| [035-public-release-and-first-run](035-public-release-and-first-run.md) | Implemented | 第六輪審查修正與公開版：範例設定無個資、中性預設名稱、空狀態、未登入提示、登入資料夾權限、README 正確、去識別化發布到公開 repo、CI 產生示範頁、MIT 授權 | 2026-12-02 審查 |
| [036-data-export-import-and-seventh-review](036-data-export-import-and-seventh-review.md) | Implemented | 完整資料匯出／匯入（換電腦、舊版搬到公開版，路徑自動改寫）與第七輪審查修正：公開版獨立資料夾、說明正確、欄位標籤、pdf.js 延後載入、bundle 最小化、外鍵、使用統計、WebKit 測試、開機自動啟動、SECURITY.md | 2026-12-02 審查 |
| [037-eighth-review-hardening-and-ux](037-eighth-review-hardening-and-ux.md) | Implemented | 第八輪審查強化：首頁新手引導卡、QUOTA_WAIT 倒數 UI、spec_trace 結構化標記、CI 平行 E2E 與 pnpm audit、20 個 Mixin 改組合、剩餘 55 個 JS 全面 // @ts-check | 2026-12-08 |
| [038-esp32-companion-bridge](038-esp32-companion-bridge.md) | Implemented | ESP32 Companion 桌面裝置同步：CSP 只多允許本機 Bridge、番茄鐘與語音摘要狀態推送、裝置遙控播放／±15 秒／倍速／書籤、裝置開始或暫停專注 | 2026-12-13 |
| [039-remote-login-page](039-remote-login-page.md) | Implemented | 遠端裝置登入頁面與撤銷 Cookie 防誤鎖：瀏覽器改回傳繁體中文登入表單、POST /_auth/login 驗證登入、已撤銷 nbs_session 不計入 429 鎖定並自動清除 | 2026-12-13 |
| [040-match-and-link-remote-notebook](040-match-and-link-remote-notebook.md) | Implemented | 連結前先列出相近遠端筆記本供使用者選擇：依課號/課名排序遠端筆記本、支援連結並可選同步既有產出（HTTP/MCP/UI 三入口一致） | 2026-12-13 |
| [041-manual-obsidian-icloud-sync](041-manual-obsidian-icloud-sync.md) | Implemented | 手動勾選同步最終筆記至 Obsidian（iCloud Drive）：只同步 03 Notes 最終 .md 筆記、支援清單勾選、不自動排程且權限不足時誠實回報指令 | 2026-12-13 |
| [042-auto-split-textbook-on-course-add](042-auto-split-textbook-on-course-add.md) | Implemented | 加入新課程時若尚無講次且 01 Materials 有整本課本，自動依目錄切章再掃描排程；後期新增課本仍保留手動切割 | 2026-12-14 |
| [043-note-studio-unified-tags-custom-prompts-and-pdf](043-note-studio-unified-tags-custom-prompts-and-pdf.md) | Implemented | 筆記生成統一標記（===END===、5層縮排、\dfrac）、模型與Notebook直選、自訂提示詞版本與確定性PDF匯出 | 2026-12-14 |
| [044-companion-focus-log](044-companion-focus-log.md) | Implemented | ESP32 Companion 專注紀錄寫回：focus_sessions 資料表（key 去重）、POST /api/focus-sessions 與今日／近 7 天摘要、MCP 查詢與需確認的寫入、專注習慣卡片顯示，Bridge 收到 pomo_done 時寫入 | 2026-12-16 |
| [045-companion-follows-page-course](045-companion-follows-page-course.md) | Implemented | ESP32 Companion 跟著網頁目前的課程與講次：連線時與切換時送出 study_ctx，Bridge 據此選課、選講次閃卡並立即更新裝置的今日卡片與摘要列 | 2026-12-16 |
| [046-studio-sites-comics-and-settings](046-studio-sites-comics-and-settings.md) | Implemented | Studio 原生 Sites（改走 R7cb6c 類型 10）、新增 Comics 產出類型（類型 12、風格/版面/篇幅設定與 PDF 下載/檢視）與 Audio Overview Immersive 新版設定 | 2026-12-20 |
