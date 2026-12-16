# SPEC-045：ESP32 Companion 跟著網頁目前的課程與講次

- **狀態**：Implemented
- **日期**：2026-12-16
- **相關任務 / ADR**：SPEC-038 / ADR-028

## 1. 目標

ESP32 桌面裝置的 Studio 頁、今日卡片與閃卡，目前用 Bridge 自己猜的課程（第一門有講次的課、最弱的講次），和使用者在網頁上正在讀的不一致；裝置上也不打算放選課介面。
成功的樣子：使用者在學習工作室切換課程或講次，裝置的 Studio 頁幾秒內就顯示「課程 · L3」，之後開啟的閃卡也是這一講的。

## 2. 使用情境

- 學生在網頁從「細胞生物學」切到「微積分」第 3 講，桌上的裝置隨即顯示 `115-1_CALC101 · L3`。
- 學生回到課程總覽（不選講次），裝置只顯示課程，閃卡回到「最弱的一講」。
- Companion 開關是關的：頁面不送任何東西（照 SPEC-038 R2）。

## 3. 需求

- **必須 (Must)**：
  - R1 Companion 連線期間，頁面目前的研讀課程或講次改變時，送出 `{"cmd":"study_ctx","course":"<課程代碼>","lecture":<講次或 null>}`；連線剛建立時也送一次。沒有選課程時 `course` 為 `null`。沒有改變時不送。
  - R2 Bridge 收到 `study_ctx` 後記住它：取課程時先用它，其次 `STUDIO_COURSE`，最後才是第一門有講次的課；有講次時，閃卡用那一講，沒有時照舊用最弱的一講（到期複習與錯題仍排在前面）。
  - R3 Bridge 收到改變後立刻推送新的今日卡片與 Studio 摘要列給裝置；有講次時摘要列的課程寫成「課程 · L講次」。
- **可選 (Nice to have)**：Bridge 重新啟動後保留上次的課程（目前由頁面重新連線時再送一次補上）。
- **不做 (Out of scope)**：裝置端選課畫面、從裝置改變網頁的課程、韌體修改。

## 4. 介面 / API

WebSocket（頁面 → Bridge），完整協定見 wk16-final `docs/ble_protocol_v1.md`：

```json
{"cmd": "study_ctx", "course": "115-1_CALC101", "lecture": 3}
{"cmd": "study_ctx", "course": "115-1_CALC101", "lecture": null}
```

Bridge 不把 `study_ctx` 轉給裝置，而是改送更新後的今日卡片與 `{"project":"115-1_CALC101 · L3", …}`。

## 5. 驗收標準

- [x] **S1** Given 上次送出的是沒有課程，When 目前課程變成 `C1` 第 3 講，Then 產生 `{"cmd":"study_ctx","course":"C1","lecture":3}`；When 課程與講次沒變，Then 不產生訊息。
- [x] **S2** Given 目前在 `C1` 第 3 講，When 回到課程總覽（講次為 null），Then 產生 `lecture: null` 的訊息；When 沒有選課程，Then `course` 為 null。
- [x] **S3** Given Companion 已連線且上次已送過 `C1` 第 3 講，When 連線中斷後重新建立，Then 再送一次目前的課程與講次。

Bridge 端的 R2、R3 在 wk16-final 的 `bridge/tests/test_study_ctx.py` 驗證。

## 6. 未決問題

- 是否要讓 Bridge 把課程寫進檔案，讓 Bridge 重啟、而網頁沒開時也記得。
