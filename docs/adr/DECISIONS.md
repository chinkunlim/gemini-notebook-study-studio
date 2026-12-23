# 架構決策 (Architecture Decision Records)

記錄「為什麼這樣設計」：每個重要的架構取捨一個檔案，之後的人（或 Agent）不用再猜。

- 新增：`python3 .agents/skills/adr-issue-tracker/scripts/tracker_cli.py --add-adr <slug> --title "標題" --agent <名字>`
- 格式：[`_TEMPLATE.md`](_TEMPLATE.md)；在相關程式碼註解加 `Refs: ADR-NNN`。
- 決策被推翻時不要刪檔，把狀態改成 `Superseded by ADR-NNN`。

> 命名規則：`_TEMPLATE.md` 是新增紀錄時要照著寫的範本；紀錄檔命名為 `NNN-<slug>.md`。整個專案只有根目錄一份 `README.md`。

## 總表

| ADR | 標題 | 狀態 | 日期 | 相關程式 |
|---|---|---|---|---|
| [ADR-001](001-notebooklm-access.md) | 以 notebooklm-py 為主、Playwright 補位操作 NotebookLM | Accepted（學習網頁的 Studio 列表與下載 cookie 由 ADR-020 改為自己實作） | 2026-10-21 | `src/notebooklm_batch_studio/adapters/notebooklm/` |
| [ADR-002](002-session-token-auth.md) | 以 session storage_state 驗證取代 .env 明文帳密 | Accepted | 2026-11-01 | `src/notebooklm_batch_studio/adapters/notebooklm/` |
| [ADR-003](003-student-study-portal-spaced-repetition.md) | 以 SQLite 與 Anki CSV 整合學生研讀工作台與間隔重複 | Accepted | 2026-11-01 | `src/notebooklm_batch_studio/adapters/db/study_repository.py, src/notebooklm_batch_studio/services/study_service.py` |
| [ADR-004](004-artifact-id-targeting.md) | 以 generate 回傳的 artifact_id 精準下載與改名，取代取最新一份 | Accepted | 2026-11-01 | `src/notebooklm_batch_studio/adapters/notebooklm/`, `src/notebooklm_batch_studio/services/artifact_runner.py` |
| [ADR-005](005-job-versions-and-generation-options.md) | 工作記錄 artifact id 與版本號，重新生成保留舊版；產出參數存於課程 | Accepted | 2026-11-01 | `src/notebooklm_batch_studio/services/course_settings.py`, `src/notebooklm_batch_studio/domain/naming.py`, `src/notebooklm_batch_studio/adapters/notebooklm/generation.py` |
| [ADR-006](006-gemini-notebook-display-name.md) | 產品改名 Gemini Notebook：只改顯示名稱，不改程式識別名稱 | Accepted | 2026-11-01 | — |
| [ADR-007](007-study-studio-visual-tiering-and-agency-architecture.md) | 研讀工作室認知視覺分級、奢華留聲形態與自主掌控架構 | Accepted（部分由 ADR-008 取代） | 2026-11-02 | `mockups_gallery.html`, `SPEC-009` |
| [ADR-008](008-v05-study-studio-shell.md) | 研讀工作室 v05 外殼：側欄導覽、設計與自訂移到側欄底部、靜態檔依職責拆分 | Accepted | 2026-11-02 | src/notebooklm_batch_studio/entrypoints/static/, docs/design/version_05_claude_template.html, SPEC-009 |
| [ADR-009](009-local-preferences-and-offline-fonts.md) | 網頁偏好記錄在本機資料庫；圖示與字型內建、可下載 Google Fonts | Accepted | 2026-11-02 | src/notebooklm_batch_studio/services/preferences_service.py, src/notebooklm_batch_studio/services/font_service.py, src/notebooklm_batch_studio/adapters/fonts/google_fonts.py, static/vendor/, tests/test_preferences.py, tests/test_fonts.py |
| [ADR-010](010-notebook-qa-notes-and-tag-system.md) | 以 NotebookLM 原生上下文整理問答精華筆記與階層標籤回灌閉環 | Accepted | 2026-11-14 | `src/notebooklm_batch_studio/services/qa_notes_service.py`, `src/notebooklm_batch_studio/services/qa_notes_formatter.py`, `src/notebooklm_batch_studio/adapters/db/notes_repository.py`, `src/notebooklm_batch_studio/entrypoints/http/qa_notes.py`, `src/notebooklm_batch_studio/entrypoints/mcp_qa_notes.py`, `src/notebooklm_batch_studio/entrypoints/static/studio-qa-drawer.js`, `src/notebooklm_batch_studio/entrypoints/static/studio-notes-tab.js`, `tests/test_qa_notes_service.py`, `tests/test_qa_notes_api.py` |
| [ADR-011](011-unified-study-hierarchy-and-literature-fetch.md) | 整合 literature-fetch 與統一學習目錄結構 (<學年>-<學期>/<科目>/<分類>) | Accepted（部分由 ADR-014 修訂） | 2026-11-22 | TASK-025, SPEC-012, `domain/study_hierarchy.py`, `services/literature/`, `services/study_migration.py` |
| [ADR-012](012-note-studio-phase1-markdown-pipeline.md) | 整合 note-studio 階段一：雙後端模組化 Markdown 筆記生成與縫合管線 | Accepted | 2026-11-23 | TASK-026, TASK-027, SPEC-013, `services/notes/`, `entrypoints/mcp_notes.py` |
| [ADR-013](013-local-security-model.md) | 本機安全模型：提示注入防線、瀏覽器設定檔與圖書館帳密 | Accepted | 2026-11-24 | src/notebooklm_batch_studio/domain/path_safety.py, src/notebooklm_batch_studio/adapters/private_dir.py, src/notebooklm_batch_studio/entrypoints/http_middleware.py, src/notebooklm_batch_studio/config/settings.py |
| [ADR-014](014-course-identity-and-study-layout.md) | 課程身分（學期＋課號）與學習資料庫目錄結構 | Accepted | 2026-11-24 | TASK-035, SPEC-014, `domain/course_identity.py`, `domain/study_layout.py`, `config/settings.py`, `services/{study_library,filing,course_lifecycle,learning_record}.py` |
| [ADR-015](015-consolidation-exclusive-guard.md) | 整併工具 --apply 獨占防護：要求停止伺服器並暫停資料夾監看器 | Accepted | 2026-11-25 | src/notebooklm_batch_studio/services/legacy_consolidation.py, src/notebooklm_batch_studio/services/watcher.py, src/notebooklm_batch_studio/entrypoints/cli_consolidate.py |
| [ADR-016](016-untrusted-learning-site-html.md) | 學習網頁以沙箱 CSP 檢視，進度經 postMessage 存回研讀工作室 | Accepted | 2026-11-25 | `entrypoints/http/learning_site.py`, `static/site-storage-shim.js`, `static/studio-site-viewer.js` |
| [ADR-017](017-real-chrome-for-notebook-and-library.md) | Gemini Notebook 登入與文獻瀏覽器改用真的 Chrome（獨立資料夾＋CDP） | Accepted | 2026-11-25 | TODO |
| [ADR-018](018-retire-migrate-study-layout.md) | 停用 migrate-study-layout，舊資料整併一律用 consolidate | Accepted | 2026-11-26 | TODO |
| [ADR-019](019-strict-csp-action-dispatcher.md) | 主畫面 CSP 拿掉 script-src 'unsafe-inline'：事件改用 data-on-* 受限解析 | Accepted | 2026-12-01 | src/notebooklm_batch_studio/entrypoints/static/studio-actions.js, src/notebooklm_batch_studio/entrypoints/http_middleware.py, tests/test_strict_csp.py |
| [ADR-020](020-own-studio-listing-public-api-only.md) | 學習網頁只用 notebooklm-py 的公開介面：Studio 列表與下載 cookie 由本專案自己實作（方案 C） | Accepted | 2026-12-01 | src/notebooklm_batch_studio/adapters/notebooklm/studio_listing.py, src/notebooklm_batch_studio/adapters/notebooklm/session_cookies.py, src/notebooklm_batch_studio/adapters/notebooklm/learning_sites.py, tests/test_studio_listing.py |
| [ADR-021](021-strict-style-csp-scheduler-remote-token.md) | 主畫面 style-src 'self'（data-style）、背景工作單一排程器、遠端連線 token | Accepted | 2026-12-02 | src/notebooklm_batch_studio/entrypoints/static/studio-styles.js, src/notebooklm_batch_studio/services/background_scheduler.py, src/notebooklm_batch_studio/entrypoints/http_token.py, tests/e2e/test_dashboard_e2e.py |
| [ADR-022](022-csrf-guard-typed-errors-composition-utc.md) | 請求防護（CSRF 與大小上限）、例外類型對應狀態碼、共用組裝、資料庫時間一律 UTC | Accepted | 2026-12-02 | entrypoints/http_guard.py, http_conventions.py, http_idempotency.py, composition.py, adapters/db/base.py; tests/test_security_032.py, tests/test_api_hardening_032.py, tests/test_utc_and_backups_032.py |
| [ADR-023](023-device-sessions-bundle-shared-engine-release-statuses.md) | 遠端裝置 session、script 合併、每個網址一個 engine、任務延後與等待驗收狀態 | Accepted | 2026-12-02 | entrypoints/http_token.py, adapters/db/remote_device_*.py, services/remote_devices.py, entrypoints/web_template.py, adapters/db/session.py, .agents/bin/finish.py, .agents/bin/agent_task.py; tests/test_remote_token.py, tests/test_load_speed_032.py, tests/test_debt_ceilings.py, tests/test_release_gate.py |
| [ADR-024](024-test-isolation-guard-and-release-updates.md) | 測試隔離守衛、設定預設路徑讀環境變數、依版本標籤更新與用 backup API 回復 | Accepted | 2026-12-02 | tests/__init__.py, config/settings.py, scripts/update.sh, scripts/release_tag.py, services/db_restore.py, scripts/rollback_drill.py; tests/test_test_isolation.py, tests/test_release_tags.py, tests/test_rollback_drill.py |
| [ADR-025](025-private-dev-repo-public-release-copy.md) | 開發 repo 改私人，公開版為每個版本去識別化後的單一 commit | Superseded by ADR-027 | 2026-12-02 | scripts/publish_public.py, .github/workflows/pages.yml, LICENSE, README.md（授權與使用聲明）; tests/test_publish_public.py |
| [ADR-026](026-full-data-export-import.md) | 完整資料匯出／匯入：單一檔案、SHA-256、只匯入新安裝、路徑前綴改寫 | Accepted | 2026-12-02 | services/data_transfer.py, services/data_import.py, adapters/db/migrate.py, entrypoints/cli_data.py, entrypoints/http/data_transfer.py, entrypoints/mcp_data_transfer.py, static/studio-data-transfer.js; tests/test_data_transfer.py, tests/test_data_transfer_api.py |
| [ADR-027](027-develop-in-public-repo.md) | 開發搬到公開 repo，私人 repo 封存 | Accepted | 2026-12-05 | docs/ROADMAP.md, .gitignore |
| [ADR-028](028-companion-bridge-connect-src.md) | 儀表板 CSP 只多允許 ESP32 Companion 本機 Bridge（ws://127.0.0.1:8765） | Accepted | 2026-12-13 | entrypoints/http_middleware.py, static/studio-companion.js; tests/test_strict_csp.py, tests/js/companion.test.mjs |
| [ADR-029](029-progressive-notebooklm-py-replacement.md) | 漸進式汰換 notebooklm-py 與 Studio 新功能自建 RPC | Accepted | 2026-12-20 | TODO |
| [ADR-030](030-gemini-web-driver-raw-cdp-vs-playwright.md) | Gemini 網頁版筆記生成要用自寫的 CDP 驅動，還是改回 Playwright（connect_over_cdp） | Proposed | 2026-12-23 | 建議兩者並存做對照實驗再決定；待使用者決定 |
