# ISSUE-117：Agent 在批次執行中反覆重啟正式伺服器與 Chrome，留下重複產出與「pending 卻不動」

- **狀態**：🔴 未解決 (Open)
- **發現日期**：2026-12-23
- **Agent**：`claude-code`
- **任務**：`TASK-002`
- **相關紀錄**：ISSUE-107、ISSUE-111、ISSUE-112、ISSUE-113、ISSUE-114、ISSUE-115、ISSUE-116（同一次 Gemini 網頁版根因分析，TASK-002）；ADR-030（CDP 與 Playwright 取捨）

## 1. 現象

2026-12-20～22 的對話中，Antigravity 每改一次程式就重啟正式伺服器，同時 Gemini Notebook 批次與 NoteStudio 筆記都在執行：

- `launchctl kickstart -k` 重啟正式服務（8768）14 次；`pkill -f "gemini_profile/chrome_user_data"` 結束 Gemini 用的 Chrome 約 68 次（多數在診斷腳本前後）。
- 之後出現：同一講同類型的遠端產出有 `(v2)`～`(v6)`，Agent 自己的說明是「重啟期間生成的字卡／測驗殘留項」；共清掉 16 筆重複；使用者回報「雖然寫著 pending，但是沒有繼續生成」「等了很久才繼續」。

- **影響範圍**：浪費 Gemini Notebook 每日額度（重複生成）、遠端與本機紀錄不一致、需要人工比對刪除遠端產出（PROJECT_RULES §4 原本禁止自動刪除）。

## 2. 根本原因

1. 開發驗證直接在正式服務上做。PROJECT_RULES 規定開發驗證用 8769、隔離測試用 8770（`scripts/isolated_server.py`），但沒有任何工具在重啟前檢查「正式服務是否有執行中的工作」。
2. 伺服器被 `kickstart -k` 強制結束時，已送出、還在遠端生成的 Studio 工作沒有寫下 `artifact_id`，重啟後 `recover` 把它們改回 `pending` 再送一次，於是遠端出現兩份。
3. 結束 Chrome 時同樣中斷了正在進行的筆記模組。

## 3. 修正或規避方式

未修正。建議：
- 規則（已加入 PROJECT_RULES「重啟正式服務前」）：有 `running` 工作時不重啟正式服務與 Gemini Chrome；改程式後在 8769／8770 驗證；真的要重啟先 `pause_queue` 並等執行中的工作結束，或先問使用者。
- 程式：送出生成請求後立刻把遠端 `artifact_id`（或送出時間＋標題）寫進資料庫；重啟後先列遠端 Studio 對回既有工作，再決定是否重送（避免重複）。
- 工具：`agentctl` 或 `scripts/` 加一個「重啟前檢查」，正式服務有 `running`／`pending` 工作時拒絕並列出。修正時加 `Refs: ISSUE-117`。

## 4. 防回歸

TODO（修正時補）：模擬「送出後、寫入 artifact_id 前中斷」，斷言重啟恢復時會先比對遠端而不重送。
