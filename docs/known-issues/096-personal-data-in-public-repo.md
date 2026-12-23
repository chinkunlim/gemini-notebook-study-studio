# ISSUE-096：公開 repo 含使用者信箱、名字縮寫與真實課程資料

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-02
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

.env.example 有真實 Gmail；網頁與示範頁寫死使用者縮寫 LK；23 個測試、規格與問題紀錄有五門真實課程的代號與名稱。

- **錯誤訊息**：（不在此重複列出個資）
- **重現步驟**：在 GitHub 公開頁面搜尋 .env.example、LK、課程代號
- **影響範圍**：任何人都能看到使用者的信箱、縮寫與修課內容

## 2. 根本原因

repo 一開始就是公開的，範例設定直接複製自個人設定，測試與紀錄使用真實課程當範例；沒有發布前的去識別化步驟。

## 3. 修正或規避方式

範例改 example.com、預設名稱改中性；原 repo 改私人；公開版由 publish_public.py 去識別化、掃描、測試後發布（ADR-025）。（相關程式碼註解加 `Refs: ISSUE-096`）

## 4. 防回歸

原本的 `scripts/publish_public.py` 與 `tests/test_publish_public.py` 已隨 ADR-027（直接在公開 repo 開發）移除；去識別化改由下列測試檢查。

- `tests/test_public_repo_hygiene.py::PublicRepoHygieneTest::test_env_example_and_static_have_no_personal_email_or_initials`

## 相關文件

- [SPEC-035](../specs/035-public-release-and-first-run.md)
