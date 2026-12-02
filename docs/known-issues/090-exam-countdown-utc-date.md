# ISSUE-090：考試倒數在台灣凌晨多算一天

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-02
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

台灣時間 00:00–08:00 打開研讀總覽，考試倒數比實際多一天（考試當天早上顯示剩 1 天）。

- **錯誤訊息**：考試當天 07:00（台灣）顯示「剩 1 天」
- **重現步驟**：TZ=Asia/Taipei，now = 前一天 23:00 UTC，呼叫 get_plan
- **影響範圍**：研讀總覽的考試倒數與排程判斷

## 2. 根本原因

study_plan_service 用 datetime.now(UTC).date()，取的是 UTC 日期。

## 3. 修正或規避方式

改用 now.astimezone().date()；週指標的標籤也改本機日期。（相關程式碼註解加 `Refs: ISSUE-090`）

## 4. 防回歸

tests/test_study_plan.py LocalDateTest（TZ=Asia/Taipei）
