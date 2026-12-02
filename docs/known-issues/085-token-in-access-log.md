# ISSUE-085：遠端 token 出現在 uvicorn 存取 log

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-02
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

用 ?token= 開頁面時，完整網址（含 token）寫進 uvicorn.access log。

- **錯誤訊息**：`GET /?token=<真實 token>&x=1 HTTP/1.1" 303`
- **重現步驟**：設定 HTTP_API_TOKEN，從手機用 ?token= 開一次網頁，看 uvicorn 存取 log
- **影響範圍**：能讀 log 的人取得遠端存取 token

## 2. 根本原因

uvicorn 的存取 log 在中介層之前就記下原始網址；專案的 log 過濾只掛在自己的 logger。

## 3. 修正或規避方式

RedactTokenFilter 掛到 uvicorn.access、uvicorn.error 與 root handler，token=*** 。（相關程式碼註解加 `Refs: ISSUE-085`）

## 4. 防回歸

tests/test_security_032.py TokenRedactionTest
