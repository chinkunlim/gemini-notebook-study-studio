# ISSUE-113：Gemini 網頁版的選擇器與模型名稱寫死在程式裡，改版一次就壞一次

- **狀態**：🔴 未解決 (Open)
- **發現日期**：2026-12-23
- **Agent**：`claude-code`
- **任務**：`TASK-002`
- **相關紀錄**：ISSUE-107、ISSUE-111、ISSUE-112、ISSUE-114、ISSUE-115、ISSUE-116、ISSUE-117（同一次 Gemini 網頁版根因分析，TASK-002）；ISSUE-119（上傳等待）；ADR-030（CDP 與 Playwright 取捨）

## 1. 現象

同一類問題在兩週內出現至少四次，每次都要改程式、重啟：

- 2026-12-13：模型選單從「4 Argon」改成「Hydrogen」，`verify_pre_send_model` 找不到舊名稱而中斷（commit `8181dc7`、`819fb5b`）。
- 2026-12-21：`Helium` 不在 `MODEL_NAME_MAPPINGS`，要臨時補（commit `30d00f2`）。
- 2026-12-21：對話改名時 `chat_title_menu` 先抓到側欄的通用「More options」按鈕（沒有 Rename），改名失敗，且第一次失敗後就不再重試。
- 2026-12-21：上傳完成的判斷要等 `uploader-file-preview` 與進度條，這兩個選擇器直接寫在 `chat_actions.py:197-198`，不在 `selectors.py`。

- **錯誤訊息**：`rename item not found`；`verify_pre_send_model` 模型不符。
- **影響範圍**：Gemini 前端每次改版都會讓批次中斷，直到有人改程式。

## 2. 根本原因

1. 選擇器沒有單一來源：`selectors.py` 之外，`chat_actions.py:27-28`、`:197-198` 還有寫死的選擇器（違反 RULE-CODE-095）。
2. 沒有 `DATA_DIR/<adapter>-override/` 覆寫機制，也沒有唯讀探查腳本與 `README_FOR_AGENTS.md`（RULE-CODE-097），所以每次改版只能由 Agent 進程式碼試錯。
3. 模型名稱是一張寫死的對照表，沒有「讀出目前選單上有哪些模型」的探查，也沒有在找不到時列出實際選項。

## 3. 修正或規避方式

未修正。建議依 RULE-CODE-097：選擇器全部搬進 `selectors.py`，支援 `DATA_DIR/gemini-override/selectors.json` 覆寫；新增唯讀探查腳本（列出目前的模型選單、回覆容器、上傳元件是否找得到）；模型找不到時把選單實際文字寫進錯誤訊息。修正時加 `Refs: ISSUE-113`。

## 4. 防回歸

TODO（修正時補）：測試覆寫檔會取代預設選擇器；用存下的真實 DOM 快照（去識別化）跑探查腳本，斷言每個必要選擇器都找得到。
