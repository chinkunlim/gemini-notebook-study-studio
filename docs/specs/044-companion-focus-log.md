# SPEC-044：ESP32 Companion 專注紀錄寫回學習工作室

- **狀態**：Implemented
- **日期**：2026-12-16
- **相關任務 / ADR**：SPEC-038 / ADR-028

## 1. 目標

ESP32 桌面裝置每完成一輪專注，Bridge 都會送出 `pomo_done`，但目前只記成「功能使用次數」（`/api/usage`），學習工作室裡看不到。
成功的樣子：裝置完成一輪專注後，學習工作室的資料庫多一筆專注紀錄，「設計與自訂 → 專注習慣」卡片顯示今天與近 7 天的專注分鐘數與輪數。

## 2. 使用情境

- 學生用桌上的 ESP32 跑了三輪 25 分鐘專注，打開學習工作室，看到「今天 75 分鐘 · 3 輪」。
- Bridge 送出後沒收到回應而重送，同一輪不會被算兩次。
- 學生想知道這週專注了多少，請 Claude（MCP）查詢，得到近 7 天每天的分鐘數。

## 3. 需求

- **必須 (Must)**：
  - R1 新資料表 `focus_sessions`：一輪專注一筆，欄位為去重鍵 `key`（唯一）、來源 `source`（目前只有 `esp32`）、課程代碼（可空）、分鐘數、結束時間（UTC）、建立時間（UTC）。以 Alembic 遷移建立。
  - R2 `POST /api/focus-sessions` 新增一筆：分鐘數 1–180、來源限 `esp32`、`key` 1–64 個英數字與 `-_`；同一個 `key` 重送時不新增，回傳 `recorded: false`。輸入不合法回 400。
  - R3 `GET /api/focus-sessions/summary` 回傳今天（伺服器本地時區）的分鐘數與輪數、近 7 天合計，以及近 7 天每天的分鐘數（最舊在前，沒有紀錄的日子為 0）。
  - R4 MCP：`get_focus_summary`（唯讀，與 R3 相同）與 `record_focus_session`（寫入，需要 `confirm=True`）。
  - R5 網頁「專注習慣」卡片顯示今天與近 7 天的專注分鐘數、輪數；頁面載入時讀取，並在收到裝置的 `pomo_done` 訊息時重新讀取。
  - R6 Bridge 收到 `pomo_done` 且 `mode` 為 `focus` 時呼叫 R2（`source: esp32`、目前課程、每輪一個新的 `key`），失敗時以同一個 `key` 重試；原本的使用次數統計照舊。Bridge 在另一個專案（wk16-final），由它的 `bridge/tests/test_focus_round.py` 與 `test_studio_api.py` 驗證。
- **可選 (Nice to have)**：之後網頁自己的番茄鐘也寫入（`source: web`）。
- **不做 (Out of scope)**：網頁番茄鐘的紀錄（裝置會鏡像網頁的回合，兩邊都寫會重複計算）、書籤、分心次數、裝置連線狀態；休息回合不記錄。

## 4. 介面 / API

```json
POST /api/focus-sessions
{"key": "esp32-3f2a9c", "source": "esp32", "minutes": 25, "course_code": "115-1_CP90000"}
→ {"recorded": true}

GET /api/focus-sessions/summary
→ {"today": {"minutes": 75, "rounds": 3},
   "week": {"minutes": 180, "rounds": 7},
   "days": [{"date": "2026-12-10", "minutes": 0}, …, {"date": "2026-12-16", "minutes": 75}]}
```

錯誤：分鐘數超出範圍、來源不是 `esp32`、`key` 格式不對 → 400 與中文說明。

## 5. 驗收標準

- [x] **S1** Given 空的資料庫，When 新增一筆 25 分鐘、key 為 `k1` 的紀錄，Then 回傳 `recorded: true`，資料表有一筆 25 分鐘、來源 `esp32` 的紀錄。
- [x] **S2** Given 已有 key `k1` 的紀錄，When 再送一次 key `k1`，Then 回傳 `recorded: false`，資料表仍只有一筆。
- [x] **S3** Given 分鐘數為 0 或 181、來源為 `web`、或 key 含空白，When 新增，Then 拋 `InvalidInputError`（HTTP 400），不寫入。
- [x] **S4** Given 今天 25 + 50 分鐘兩筆、3 天前 30 分鐘一筆、8 天前 40 分鐘一筆，When 讀取摘要，Then 今天 75 分鐘 2 輪、近 7 天 105 分鐘 3 輪，`days` 有 7 天且最後一天 75、3 天前那天 30。
- [x] **S5** Given HTTP 應用，When `POST /api/focus-sessions` 後 `GET /api/focus-sessions/summary`，Then 摘要包含剛新增的分鐘數。
- [x] **S6** Given MCP 工具，When 呼叫 `record_focus_session` 但沒有 `confirm=True`，Then 不寫入並回傳 `confirmed: false`；When `confirm=True`，Then 寫入；`get_focus_summary` 回傳與 HTTP 相同的摘要。
- [x] **S7** Given 摘要資料，When 網頁組出顯示文字，Then 為「今天 75 分鐘 · 2 輪」與「近 7 天 105 分鐘 · 3 輪」；沒有紀錄時顯示「還沒有專注紀錄」。

## 6. 未決問題

- 網頁番茄鐘也要記錄時，要先決定與裝置鏡像回合的去重方式（例如以回合開始時間當 key）。

## 相關文件

- [ISSUE-103](../known-issues/103-server-starts-with-pending-migration.md)
