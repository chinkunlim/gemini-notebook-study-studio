# ISSUE-087：GET 與 HEAD 共用路由造成 OpenAPI operationId 重複

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-02
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

產生 api.d.ts 時 openapi-typescript 警告 operationId 重複，Open WebUI 工具名稱也會衝突。

- **錯誤訊息**：openapi-typescript：`duplicate operationId`
- **重現步驟**：`uv run python scripts/gen_api_types.py`
- **影響範圍**：產出 HTTP 下載的 GET/HEAD 路由；Open WebUI 工具名稱衝突

## 2. 根本原因

api_route(methods=[GET, HEAD]) 讓兩個方法共用同一個 operation_id。

## 3. 修正或規避方式

HEAD 另外用 add_api_route(..., methods=[HEAD], include_in_schema=False) 註冊。（相關程式碼註解加 `Refs: ISSUE-087`）

## 4. 防回歸

tests/test_frontend_types.py（api.d.ts 最新）與 tests/test_api_and_mcp.py operationId 唯一
