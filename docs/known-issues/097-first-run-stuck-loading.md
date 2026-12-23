# ISSUE-097：全新安裝時弱點複習與今日打卡停在「讀取中…」，未登入時主控台有錯誤

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-02
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

沒有課程時，弱點複習顯示「讀取錯題中…」、今日打卡顯示「讀取中…」永遠不變；未登入 Gemini Notebook 時額度 API 回 401，主控台出錯，畫面只寫「無法讀取額度」。

- **錯誤訊息**：`Failed to load resource: the server responded with a status of 401 (Unauthorized)`；畫面停在「讀取錯題中…」
- **重現步驟**：全新安裝、沒有課程、未登入，打開研讀總覽與弱點複習
- **影響範圍**：每個新使用者第一次打開就會看到

## 2. 根本原因

載入函式在沒有課程時直接 return，沒有換成空狀態；額度 API 把「未登入」當錯誤。所有瀏覽器測試都先放了課程資料，所以沒抓到。

## 3. 修正或規避方式

renderNoCourseStates() 在沒有課程時顯示說明與加入課程按鈕；額度 API 未登入時回 200 {signed_in:false}，網頁顯示「尚未登入 Gemini Notebook」與登入按鈕。（相關程式碼註解加 `Refs: ISSUE-097`）

## 4. 防回歸

- `tests/e2e/test_first_run_e2e.py::FirstRunE2ETest::test_every_page_settles_without_errors`

原紀錄（2026-12-23 前）：tests/e2e/test_first_run_e2e.py（空白安裝走過五個頁面：無殘留讀取文字、無主控台錯誤、有登入提示、無人名）

## 相關文件

- [SPEC-035](../specs/035-public-release-and-first-run.md)
