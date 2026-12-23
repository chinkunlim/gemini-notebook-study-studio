# ADR-030：Gemini 網頁版筆記生成要用自寫的 CDP 驅動，還是改回 Playwright（connect_over_cdp）

- **狀態**：Proposed <!-- Proposed | Accepted | Superseded by ADR-NNN -->
- **日期**：2026-12-23
- **Agent**：`claude-code`
- **任務**：`TASK-002`
- **相關紀錄**：ISSUE-107、ISSUE-111、ISSUE-113、ISSUE-115、ISSUE-116、ISSUE-120、ADR-017

## 1. 背景與問題

2026-12-21 Antigravity 把 Gemini 網頁版筆記生成從「Playwright `connect_over_cdp` 接上真 Chrome」換成自己寫的 CDP 驅動（`cdp_transport.py` 270 行、`cdp_page.py` 402 行、`cdp_locator.py` 382 行），理由是 Playwright 接上時送出的 `Runtime.enable`／utility world 會讓 Gemini 的 `processSession` 停住（ISSUE-107）。這個判斷只做過一次實測，同一時間還改了送出方式與上傳流程（ISSUE-116），也沒有寫 ADR。

**目前各處的分工**（2026-12-23 盤點）：

| 用途 | 啟動方式 | 接上方式 |
|---|---|---|
| Gemini 網頁版筆記生成 | `chrome_session.ensure_chrome` 真 Chrome、獨立資料夾 | **自寫 CDP**（`adapters/gemini/cdp_*.py`） |
| Gemini 登入確認 | 同上 | Playwright `connect_over_cdp`，短暫接上（`auth_runtime.py`） |
| Gemini Notebook（NotebookLM）登入 | 同上，另一個資料夾（ADR-017） | Playwright `connect_over_cdp` |
| 文獻瀏覽器 | 同上，另一個資料夾（ADR-017） | Playwright `connect_over_cdp`（`literature/browser.py`） |
| HTML 轉 PDF | Playwright 啟動無頭 Chromium（不登入） | Playwright |
| 測試 | Playwright 啟動無頭 Chromium＋本機假頁面 | — |

所以「真 Chrome」這件事已經全面做到（ADR-017，符合 RULE-CODE-090）；真正要決定的只有 **Gemini 筆記生成這一條要用哪個接上層**。

**兩邊各自遇過的問題**：

- Playwright：ISSUE-107（疑似 `Runtime.enable` 讓 `processSession` 停住，未重現驗證）；note-studio 時期的舊紀錄（Playwright 啟動卡住，加了 60 秒看門狗）；需要 Node driver 子程序。
- 自寫 CDP：ISSUE-120（WebSocket 分段、`send` 沒期限、`goto` 太早回傳、`Browser.close` 關掉整個 Chrome，已修）；沒有自動等待，`:has-text` 等選擇器語法要自己模擬；單元測試原本只檢查「有送出指令」（ISSUE-115）；`browser_session.py` 還留著用不到的 Playwright 看門狗。
- **和接上層無關的問題**（換哪一邊都要修）：完成判斷（ISSUE-111）、剪貼簿（ISSUE-112）、選擇器與模型名稱寫死（ISSUE-113）、固定逾時與沒有單步重試（ISSUE-114）、批次中重啟服務（ISSUE-117）。12 月的失敗大多屬於這一類。

## 2. 評估過的方案

| 方案 | 優點 | 缺點 |
|---|---|---|
| A. 維持自寫 CDP（現況） | 不送 `Runtime.enable`；不需要 Node 子程序；目前正在用 | 約 1,050 行自己維護的協定與選擇器引擎；Chrome 協定變動要自己追；ISSUE-107 的前提沒有被驗證過 |
| B. 改回 Playwright `connect_over_cdp` | 成熟、有自動等待與完整選擇器；和登入、文獻瀏覽器同一套；可刪掉約 1,050 行；RULE-CODE-095 的看門狗已經寫好 | 如果 ISSUE-107 是真的，會再遇到停住 |
| C. 保留自寫 CDP，但 WebSocket 改用維護中的套件（如 `websocket-client`） | 傳輸層不用自己寫；保留「不送 Runtime.enable」 | 多一個依賴（要 `uv add`）；選擇器引擎仍是自己的 |
| D. 兩種接上層並存，用設定 `GEMINI_DRIVER_BACKEND=cdp|playwright` 切換，先做對照實驗再決定（**建議**） | 用資料決定，不再憑一次觀察；隨時可退回 | 實驗期間要維護兩套；要從 `30d00f2^` 找回 Playwright 版的頁面接上程式 |

對照 RULE-CODE-090～097：

| 規則 | A | B | C | D |
|---|---|---|---|---|
| 090 真 Chrome、獨立資料夾、不帶自動化參數 | ✅ | ✅（同一個 `ensure_chrome`） | ✅ | ✅ |
| 091 憑證暫存＋驗證、600 | ✅（ISSUE-121 已修） | ✅（同一個寫檔函式） | ✅ | ✅ |
| 092 登入判斷看 cookie | 和接上層無關 | 同左 | 同左 | 同左 |
| 095 看門狗與逾時、選擇器集中、核對模型 | 逾時自己做（ISSUE-120 已補期限） | 看門狗已有 | 同 A | 兩者都要 |
| 096 測試用假 CDP 端點 | 要自己寫假 WebSocket（`test_cdp_robustness.py` 已開始） | 可用本機 Chromium＋假頁面 | 同 A | 兩者都要 |
| 097 README、選擇器覆寫、快照、探查腳本 | 都還沒有，和接上層無關 | 同左 | 同左 | 同左 |

## 3. 決策與理由

**待使用者決定。** 建議 D：

1. 預設維持 `cdp`（現在能跑的版本），加入 `playwright` 選項。
2. 對照實驗：同一章、同一個模型、同一個時段，每種各跑 5 次，**只改接上層這一個變數**，記錄停住次數、完整成功次數、每章耗時（ISSUE-116 的方法）。
3. Playwright 沒有比較差 → 改採 B，刪掉自寫 CDP；自寫 CDP 明顯比較好 → 採 A，之後再評估 C。結果寫回本 ADR 並改成 Accepted。

在做實驗之前，先修完 ISSUE-111～114 這些和接上層無關的問題，否則兩邊都會失敗，比不出差別。

## 4. 影響與代價

- 採 D：要新增設定與 Playwright 版頁面接上（約 100 行），實驗要使用者在真實帳號上跑約 10 章，佔用 Gemini 配額。
- 採 B：可刪 `cdp_transport.py`、`cdp_page.py`、`cdp_locator.py` 與 `tests/gemini/test_cdp_*.py`；ISSUE-107 改回 Open 觀察。
- 採 A：要清掉 `browser_session.py` 裡用不到的 Playwright 看門狗，並為 `cdp_locator` 補真 Chromium 的選擇器測試。
- 不論哪個方案，RULE-CODE-097（`README_FOR_AGENTS.md`、選擇器覆寫檔、探查腳本）都要補，追蹤在 ISSUE-113／ROADMAP R-19。
