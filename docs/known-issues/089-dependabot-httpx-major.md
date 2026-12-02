# ISSUE-089：Dependabot uv 更新每週失敗並提出大版本

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-02
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

uv 更新工作紅燈；同時提出 pypdf 7、TypeScript 7、watchdog 7。

- **錯誤訊息**：`Because notebooklm-py>=0.8.6 depends on httpx>=0.27.0,<0.29 and your project depends on httpx==0.29.0 ...`
- **重現步驟**：第一次推送 .github/dependabot.yml 後的 uv 更新工作
- **影響範圍**：每週一次紅燈；大版本 PR 讓 CI 變紅（pypdf 7）

## 2. 根本原因

notebooklm-py 0.8.6 限制 httpx<0.29，Dependabot 想升 httpx 0.29 解析失敗；設定沒有排除 semver-major。

## 3. 修正或規避方式

dependabot.yml 忽略 httpx>=0.29 與所有 semver-major；CI 的 push 只在 main，PR 不再跑兩次。（相關程式碼註解加 `Refs: ISSUE-089`）

## 4. 防回歸

tests/test_ci_status.py test_dependabot_skips_majors_and_pinned_httpx
