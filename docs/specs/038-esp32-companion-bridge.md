# SPEC-038：ESP32 Companion 桌面裝置同步（專注計時與語音摘要遙控）

- **狀態**：Implemented
- **日期**：2026-12-13
- **相關任務 / ADR**：TASK-001 / ADR-028

## 1. 目標

使用者在書桌上放一台 ESP32 桌面小裝置（另一個專案 `wk16-final`），透過 Mac 上的 BLE Bridge（`ws://127.0.0.1:8765`）與學習工作室同步。
成功的樣子：在網頁按「開始專注」，裝置立刻顯示同一個倒數與呼吸光環；聽語音摘要時，裝置能播放／暫停、±15 秒、換速度、標記重點，且看得到播放進度。

## 2. 使用情境

- 學生開始一輪專注：裝置自動切到專注計時，餘光看得到剩下幾分鐘，不必拿手機看時間。
- 學生靠在椅背上聽語音摘要：用裝置倒退 15 秒重聽難點，或按「標記」記下這個時間點。
- 裝置或 Bridge 沒開：網頁照常運作，不出錯、不在主控台狂噴錯誤。

## 3. 需求

- **必須 (Must)**：
  - R1 頁面的內容安全政策只多允許 `ws://127.0.0.1:8765` 這一個連線目的地，其他對外連線照舊封鎖。
  - R2 預設不連線：只有在設定頁打開「同步 ESP32 桌面裝置」（偏好設定 `companion`，預設 `false`）後才連線；開啟期間連線失敗時以 1.5 → 10 秒逐步拉長重試；關閉時關掉連線並停止重試（ISSUE-102：瀏覽器會把連線失敗寫進主控台，程式擋不掉）。
  - R3 番茄鐘開始／暫停／進入休息時，送出 `pomo_cmd`（1 專注、2 休息、3 暫停）與剩餘秒數 `pomo_sec`。
  - R4 語音播放、暫停、換速度時立即送出狀態；播放中每 5 秒送一次進度（`a_pos`、`a_dur`）。
  - R5 收到裝置的 `audio_ctrl`（`play_pause`、`seek_back`、`seek_fwd`、`rate_cycle`、`bookmark`、`sync`）時，操作頁面自己的播放器（`setPlaying`、`seek`），沒有載入語音時不動作。
  - R6 `bookmark` 把「講次、標題、秒數、時間」存進本機（最多 200 筆），並以提示訊息告知。
  - R7 收到裝置的 `studio_action`（`focus_start`、`focus_pause`）時，開始或暫停網頁的番茄鐘。
- **可選 (Nice to have)**：網頁顯示裝置連線狀態圓點。
- **不做 (Out of scope)**：裝置端畫面、BLE 連線、閃卡刷題（由 Bridge 直接呼叫既有 HTTP API）。

## 4. 介面 / API

WebSocket 文字訊息，每則一個 JSON 物件（完整協定見 wk16-final `docs/ble_protocol_v1.md`）。

```json
{"pomo_cmd": 1, "pomo_sec": 1500}
{"a_title": "L03 Derivatives", "a_play": 1, "a_pos": 724, "a_dur": 1835, "a_rate": "1.25x"}
{"cmd": "audio_ctrl", "act": "seek_back"}
{"cmd": "studio_action", "action": "focus_start"}
```

## 5. 驗收標準

- [x] **S1** Given 儀表板的安全標頭，When 讀取 `connect-src`，Then 只有 `'self'` 與 `ws://127.0.0.1:8765`。
- [x] **S2** Given 番茄鐘由停止變成專注中，When 比較前後狀態，Then 產生 `{"pomo_cmd":1,"pomo_sec":剩餘秒數}`；變成休息中產生 `pomo_cmd:2`；停止產生 `pomo_cmd:3`；沒有變化不產生訊息。
- [x] **S3** Given 播放器正在播放第 3 講，When 組語音狀態，Then 包含標題（最多 40 字）、`a_play:1`、整數的 `a_pos` 與 `a_dur`、`a_rate`。
- [x] **S4** Given 收到 `{"cmd":"audio_ctrl","act":"seek_back"}`，When 處理，Then 呼叫 `seek(目前秒數-15)`，且不小於 0。
- [x] **S5** Given 收到 `bookmark`，When 處理，Then 本機書籤多一筆含講次與秒數的紀錄，超過 200 筆時丟掉最舊的。
- [x] **S6** Given 收到 `{"cmd":"studio_action","action":"focus_start"}`，When 番茄鐘沒在跑，Then 呼叫 `setPomoRunning(true)`。
- [x] **S7** Given 頁面剛載入、Companion 開關是關的，When 經過任何時間，Then 不開任何 WebSocket；When 打開開關，Then 連到 `ws://127.0.0.1:8765`；When 再關掉，Then 關閉連線且不再重試。

## 6. 未決問題

- 書籤目前只存在瀏覽器本機；之後可改存到資料庫並顯示在講次頁。

## 相關文件

- [SPEC-044](044-companion-focus-log.md)
- [SPEC-045](045-companion-follows-page-course.md)
