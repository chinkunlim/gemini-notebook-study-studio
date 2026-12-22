# ISSUE-088：ci_status.py 把 Dependabot 分支的 run 當成 main

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-02
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

推送後 ci_status.py --wait 很快結束，列出的是 Dependabot 分支的結果，main 的 CI 還在跑。

- **錯誤訊息**：`✅ Dependabot Updates success b4fe03b`（main 的 CI 尚未完成）
- **重現步驟**：推送後 Dependabot 開了 PR，馬上執行 `uv run python scripts/ci_status.py --wait`
- **影響範圍**：Agent 回報「CI 綠燈」時可能看的是別的分支

## 2. 根本原因

gh run list 沒有限定分支，每個 workflow 只取最新一筆；Dependabot 同時開了 5 個 PR。

## 3. 修正或規避方式

只讀目前分支（--branch 可指定），等到 HEAD 的每個 workflow 都有結果。（相關程式碼註解加 `Refs: ISSUE-088`）

## 4. 防回歸

tests/test_ci_status.py BranchScopeTest

## 相關文件

- [SPEC-033](../specs/033-fourth-review-fixes.md)
