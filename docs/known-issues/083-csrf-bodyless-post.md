# ISSUE-083：沒有 body 的 POST 可被其他網站表單觸發

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-02
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

其他網站用 <form method=post> 可觸發資料庫檢查、佇列開始等 23 個端點（瀏覽器對簡單表單請求不做 CORS 預檢）。

- **錯誤訊息**：`403 {"code":"forbidden","detail":"拒絕來自其他網站的請求"}`（修正後）；修正前回 200 並執行
- **重現步驟**：其他網站放 `<form method=post action=http://127.0.0.1:8768/api/system/db-check>` 自動送出
- **影響範圍**：開著本機網頁時瀏覽任一惡意網站，可觸發 23 個會改資料或耗額度的端點

## 2. 根本原因

只有 Host 檢查與 CORS，沒有檢查 Origin／Sec-Fetch-Site；沒有 body 的端點不需要 JSON content-type，所以是簡單請求。

## 3. 修正或規避方式

RequestGuardMiddleware 對非安全方法檢查 Origin 與 Sec-Fetch-Site（ADR-022）。（相關程式碼註解加 `Refs: ISSUE-083`）

## 4. 防回歸

tests/test_security_032.py CsrfTest

## 相關文件

- [SPEC-032](../specs/032-strict-review-hardening.md)
