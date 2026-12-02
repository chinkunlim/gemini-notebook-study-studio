# ISSUE-093：MCP 工具與部分服務的例外沒有記 log

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-02
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

33 處 except Exception 直接回傳錯誤或略過，log 裡看不到原因。

- **錯誤訊息**：（log 中沒有任何紀錄，只有 MCP 回應裡的 error 字串）
- **重現步驟**：讓任一 MCP 工具的服務拋出例外
- **影響範圍**：Agent 呼叫失敗時無法從 DATA_DIR/logs 追查原因

## 2. 根本原因

早期 MCP 工具只把錯誤包成 JSON 回給 AI；有 5 個模組甚至沒有 logger（違反核心規則 12）。

## 3. 修正或規避方式

全部補上 logger.warning(..., exc_info=True) 或 debug，並補建模組 logger；except-pass 改為記 log。（相關程式碼註解加 `Refs: ISSUE-093`）

## 4. 防回歸

tests/test_debt_ceilings.py（services 的 except Exception 數量上限、禁止 except-pass）
