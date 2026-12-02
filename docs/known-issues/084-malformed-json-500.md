# ISSUE-084：text/plain 或壞掉的 JSON 讓 API 回 500

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-02
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

JSON 端點收到 text/plain body 時回 500 而不是 422。

- **錯誤訊息**：`500 Internal Server Error`（TypeError: Object of type bytes is not JSON serializable）
- **重現步驟**：`curl -X POST -H 'content-type: text/plain' -d '{"names":["x"]}' /api/data/deleted/purge`
- **影響範圍**：所有 JSON 端點；用戶端看不到正確的 422 說明

## 2. 根本原因

422 處理器直接序列化 exc.errors()，其中含 bytes 等無法 JSON 化的值，處理器本身拋例外。

## 3. 修正或規避方式

422 處理器改用 jsonable_encoder。（相關程式碼註解加 `Refs: ISSUE-084`）

## 4. 防回歸

tests/test_security_032.py MalformedAndSizeTest
