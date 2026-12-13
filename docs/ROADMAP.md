# 待辦與待驗收（ROADMAP）

> 這份清單在私人開發 repo 與公開版（gemini-notebook-study-studio）**都有**，所以只寫去識別化的內容：
> 不寫真實課程、姓名或帳號。實際的課程細節只記在私人 repo 的任務卡。
> Agent 開工時先讀這份；使用者問「還有什麼要做」時，連同「待你測試」一起提醒。

最後更新：2026-12-08（v0.1.5）

## 1. 發版門檻

- **v0.2** 要等第 3 節的 #12、#13、#15 通過（和真實產出有關的使用者測試）。在那之前只發 v0.1.x 修補版。
- 發版：執行 `python3 scripts/agentctl.py finish --tag --bump patch`，經使用者同意後推送 `main` 與標籤（`git push origin main --follow-tags`），再用 `python3 scripts/release_tag.py notes vX.Y.Z > notes.md && gh release create vX.Y.Z --notes-file notes.md` 建立 GitHub Release（詳見 ADR-027）。

## 2. 暫停中的功能（使用者決定，等使用者說要做再開始）

| 項目 | 狀態 | 說明 | 規格 |
|---|---|---|---|
| 只記錄的課程連結既有 Gemini Notebook | ⏸ 暫停（2026-11-25，耗額度與 token） | 已有筆記本但只登記紀錄的課程，依檔名對上既有來源（不重新上傳），之後就能產生學習網頁等新產出 | [SPEC-024](specs/024-link-record-only-course-to-existing-notebook.md) |
| 整本書的學習網頁（B 版） | ✅ 2026-12-14 | 每講（A 版）與整本書版本（`course_learning_site`）皆已於真實帳號生成並於研讀工作室實機驗收通過 | [SPEC-026](specs/026-pending-acceptance-and-manual-tests.md) A1、[SPEC-021](specs/021-learning-site-artifacts.md) |
| 講次同時用講義與課本章節（「both」） | 可選，未排入 | 只在需要時另開規格 | [SPEC-025](specs/025-robustness-backlog.md) R4 |

## 3. 待你測試（需要使用者本人：真實帳號、手機、額度或外部 App）

| # | 項目 | 狀態 | 你要做的 | 達標條件 |
|---|---|---|---|---|
| 5 | Obsidian 標籤 | ⏳ 等 #6 有問答筆記 | 用 Obsidian 開 `study/<學期>/<課程>/03 Notes/QA_Notes/` | 側欄標籤樹出現 `#課程/…`、`#掌握度/…` |
| 6 | 問答抽屜實際提問 | ✅ 2026-12-13 | 研讀工作室按 ⌘J 問一個簡單問題 → 存成問答筆記 → 展開大頁（含停止中斷功能與 SPEC-041 iCloud Obsidian 同步） | 已實測取得回答、存檔至 `03 Notes/QA_Notes/` 並成功同步 Obsidian（大頁篩選與 `#` 標籤樹可再隨時檢視） |
| 7 | Open WebUI | ✅ 2026-12-13 | Open WebUI →「設定 → 工具」新增 OpenAPI 伺服器 `http://127.0.0.1:8778/openapi-study.json`，對話中問「某門課做到哪了」 | 已以 `gemma4:latest` 實測呼叫 `list_courses` 通過 |
| 12 | 多資料夾上傳 | ✅ 2026-12-14 | 加 2 門課並開始生成 | 已建立 2 本筆記本、13 + 18 講 PDF 全數上傳就緒，重新掃描回傳 0 筆新工作不重複上傳 |
| 13 | 真實產出與 v2 | ✅ 2026-12-14 | 一講跑完整產出，再按一次「重新生成」 | 已完成測驗、閃卡、語音摘要、心智圖等真實產出，重新生成保留 v1 並新增 `_v2` |
| 15 | 八階段走一輪 | ✅ 2026-12-14 | 和 #13 一起做（介面部分已在隔離環境走完） | 瀏覽器實機走完總覽、批次、工作室（報告／測驗作答／閃卡評分／心智圖／語音播放／學習網頁）、弱點複習與問答，全程 0 console/4xx/5xx 錯誤 |
| 16 | 舊學期課程 | ✅ 2026-12-13 | 把以前學期的課程資料夾複製到 `study/<學期>/` 後告訴 Agent | 依學期登錄、0 筆新工作、33 項既有產出收編並可開啟 |
| 22 | 手機登入與撤銷 | ✅ 2026-12-13 | 手機經 Tailscale 登入（含帳密表單／`?token=`）；在 Mac「設計與自訂 → 遠端裝置」撤銷 | 清單出現手機；撤銷後無法進入，其他裝置照常（SPEC-039） |
| 23 | iPhone 離線 | ✅ 2026-12-13 | 經 `tailscale serve`（https）開過講義與測驗後開飛航模式再開 | 頁面與看過的講義、測驗可快速離線打開 |
| 24 | 功能使用檢討 | ⏳ 2026-12-30 | 到期時由 Agent 執行 `uv run python scripts/usage_review.py --days 28` | 使用者決定哪些功能留、合併或移除 |

規則：Agent 能自己驗證的（隔離環境、腳本、瀏覽器）直接驗證；只有上表這類需要使用者本人的才列在這裡。使用者回報後由 Agent 判定是否達標並更新狀態。

## 4. 要持續觀察的已知問題（根因在外部，只能規避）

| 問題 | 為什麼還開著 | 何時要回頭看 |
|---|---|---|
| [ISSUE-042](known-issues/042-literature-openalex-wrong-paper.md) OpenAlex 開放取用連結可能指到別篇 | 外部資料品質 | 文獻下載後標題比對失敗變多時 |
| [ISSUE-070](known-issues/070-notebooklm-py-rejects-html-download.md) notebooklm-py 拒絕下載 HTML | 上游套件行為 | 升級 notebooklm-py 時（PROJECT_RULES「升級 notebooklm-py」清單） |
| [ISSUE-071](known-issues/071-site-rename-becomes-filename.md) 學習網頁改名變成檔名 | Gemini Notebook 端行為 | 同上 |

## 5. 技術債（只減不增，見 `tests/test_debt_ceilings.py`）

- mixin 0 個（已於 SPEC-037 歸零）、services 層 `except Exception` 34 處、未型別腳本的型別提示 0 個（已於 SPEC-037 歸零）：重構相關檔案時順手降低 `except Exception` 上限。
