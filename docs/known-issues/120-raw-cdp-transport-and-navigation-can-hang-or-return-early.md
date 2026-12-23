# ISSUE-120：自寫 CDP 層可能永遠卡住、接錯訊息、換頁太早回傳，還會關掉使用者的 Chrome

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-23
- **Agent**：`claude-code`
- **任務**：`TASK-002`
- **相關紀錄**：ISSUE-107、ISSUE-115；ADR-030（CDP 與 Playwright 取捨）

## 1. 現象

ISSUE-107 為了繞過 Playwright 注入而手寫的 CDP 層（`adapters/gemini/cdp_transport.py`、`cdp_page.py`）有四個邊界問題，審查時發現（2026-12-23），單元測試只檢查「有送出指令」所以沒抓到（ISSUE-115）。

- **錯誤訊息**：無；症狀是批次卡住到外層逾時，或換頁後立刻找不到元素。
- **重現步驟**：見防回歸測試的四種情境。
- **影響範圍**：所有走 Gemini 網頁版的筆記生成。

## 2. 根本原因

1. `_read_message` 不看 WebSocket FIN 位元，靠「JSON 解析失敗」判斷訊息未完：一則壞掉的訊息會和之後所有訊息黏在一起，永遠解析不出來。
2. `send` 等回覆時只有每次 `recv` 的 socket 逾時；Chrome 持續送事件（Network、Page…）時每次都有資料，等待就沒有上限。
3. `goto`／`reload` 送出後立刻讀 `document.readyState`；舊頁面本來就是 `complete`，所以常在新頁面開始載入前就回傳；逾時也只是靜默返回，`Page.navigate` 的 `errorText` 被忽略。
4. `CdpBrowser.close` 對每個分頁送 `Browser.close`，會關掉整個 Chrome（使用者的真實設定檔與其他分頁）。`browser_session._release` 以為 `context.pages` 是所有分頁，實際只有自己這一頁，「沒人用就關 Chrome」的判斷沒有意義。

## 3. 修正或規避方式

- `_read_frame` 回傳 FIN；`_read_message` 依 FIN 組訊息，ping/pong 可夾在分段之間，壞訊息記 warning 後丟棄、不黏到下一則。
- `send(..., timeout=None)` 有總期限（預設 socket 逾時的兩倍），每次 `recv` 的逾時縮到剩餘時間，過期拋 `TimeoutError`。
- `goto`／`reload` 先在舊頁面設 `window.__nbsNav` 標記，等標記消失（新文件）且 `readyState` 就緒才回傳；同頁導覽（沒有 `loaderId`）只等就緒；`errorText` 拋 `RuntimeError`，逾時拋 `TimeoutError`。
- `CdpBrowser.close` 只關自己的 WebSocket；`_release` 只關自己的分頁，Chrome 保持執行。
- 程式碼註解：`Refs: ISSUE-120`。

## 4. 防回歸

- `tests/gemini/test_cdp_robustness.py::CdpTransportTest`（分段夾 ping、壞訊息不黏、總期限）
- `tests/gemini/test_cdp_robustness.py::CdpNavigationTest`（等新文件、reload、逾時、導覽錯誤）
- `tests/gemini/test_cdp_robustness.py::CdpBrowserCloseTest::test_close_does_not_send_browser_close`

## 相關文件

- [ISSUE-121](121-gemini-storage-state-written-world-readable-non-atomic.md)
