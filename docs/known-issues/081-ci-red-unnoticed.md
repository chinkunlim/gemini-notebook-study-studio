# ISSUE-081：GitHub CI 與 Pages 連續失敗卻沒人發現

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-02
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

多次推送後 CI 一直是紅燈、GitHub Pages 部署失敗，本機的 agentctl check 與測試全部通過，所以沒有被注意到。

- **錯誤訊息**：`playwright._impl._errors.Error: BrowserType.launch: Executable doesn't exist at /home/runner/.cache/ms-playwright/chromium_headless_shell-1248/...`；Pages：`Liquid syntax error (line 116): Variable '{{", text) ...' was not properly terminated`。
- **重現步驟**：推送到 GitHub → Actions 的 CI 與 pages-build-deployment 都失敗；本機 `agentctl check` 與 `unittest` 全部通過。
- **影響範圍**：2026-11-30 起所有推送（含 `f67f721`、`2ba78ef`）；CI 失去攔截作用，示範頁無法更新。

## 2. 根本原因

(1) 4 個 Gemini 測試會啟動真的 Playwright Chromium，CI 沒有安裝瀏覽器；(2) GitHub Pages 用 Jekyll 處理 docs/，開發計畫檔中的 {{ 被當成 Liquid 樣板而報錯；(3) 沒有任何地方顯示 CI 結果。

## 3. 修正或規避方式

CI 安裝 Chromium（playwright install --with-deps chromium），本機沒有瀏覽器時這些測試跳過；docs/.nojekyll；新增 scripts/ci_status.py（推送後執行，失敗時 exit 1）與 README 的 CI 徽章。（相關程式碼註解加 `Refs: ISSUE-081`）

## 4. 防回歸

- `tests/test_ci_status.py::CiStatusTest::test_description_marks_failure`
- `tests/test_ci_status.py::CiStatusTest::test_ci_installs_chromium_and_buffers_output`
- `tests/test_ci_status.py::BranchScopeTest::test_waits_until_head_runs_exist_and_finish`

原紀錄（2026-12-23 前）：tests/test_ci_status.py（CI 設定含 Chromium 安裝與 -b、docs/.nojekyll 存在、腳本能分辨最新一次失敗）；PROJECT_RULES：推送後執行 ci_status.py --wait。

## 相關文件

- [SPEC-031](../specs/031-multi-role-optimization.md)
