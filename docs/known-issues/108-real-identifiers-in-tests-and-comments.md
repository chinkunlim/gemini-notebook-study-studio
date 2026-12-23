# ISSUE-108：測試與程式註解含疑似真實的課號、課名、學校與圖書館代碼

- **狀態**：🟡 已規避 (Mitigated)
- **發現日期**：2026-12-14
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

2026-12-14 推送前掃描：3 個測試檔與 2 個程式註解含疑似真實的課號與課名，文獻轉接器註解與測試含學校縮寫、學校網域與圖書館 EBSCO 帳號代碼，都已在公開 repo 歷史中（值不寫在這裡）

- **錯誤訊息**：無（推送前的本機掃描結果；只記錄位置與數量，不寫出值，見 TEMPLATE_FEEDBACK E15 第 7 點）
- **重現步驟**：在 commit `9681cc0` 之前的版本，用本機 denylist（真實課號、課名、學校縮寫、圖書館代碼）對 `git grep` 比對 `src/`、`tests/`，命中 `tests/test_obsidian_sync.py`、`tests/test_remote_notebook_match.py`、`tests/test_note_studio_spec043.py`、`tests/literature/test_literature.py`、`entrypoints/mcp_queue_tools.py`、`services/remote_notebook_match.py`、`adapters/literature/{airiti,browser,ebsco}.py`
- **影響範圍**：公開 repo 的歷史紀錄（依使用者決定不改寫歷史）；目前版本已不含這些值。另有疑似由真實課號換一個數字而來的 `CP90210` 與幾個課名留在 CHANGELOG、README、ISSUE、ADR、提示詞範本，使用者 2026-12-14 決定先不處理（ROADMAP R-15）

## 2. 根本原因

測試與範例直接沿用真實課程資料；去識別化曾用「真實課號換一個數字」的方式，容易反推；tests/test_public_repo_hygiene.py 只檢查 .env.example 與網頁靜態檔，不檢查 tests、docs 與程式註解；pre-commit 只擋 key 格式、不擋個資

## 3. 修正或規避方式

使用者決定換成虛構值、不改寫歷史：課號課名改成 CP91001／範例研究法與 CP90000／細胞生理學，學校改 the library／example.edu，EBSCO 代碼改讀 .env 的 EBSCO_PROFILE、測試用 demo123（commit 9681cc0）；推送前掃描與 denylist 列為 R-15（相關程式碼註解加 `Refs: ISSUE-108`）

## 4. 防回歸

`tests/test_remote_notebook_match.py`、`tests/test_obsidian_sync.py`、`tests/test_note_studio_spec043.py`、`tests/literature/test_literature.py` 改用虛構值後全部通過（48 項；全部快速測試 855 項通過）。**還沒有**防止真實資料再被寫進來的自動檢查：`tests/test_public_repo_hygiene.py` 只檢查 `.env.example` 與網頁靜態檔；推送前掃描（範圍內所有 commit、email 允許清單、本機 denylist、CI gitleaks）列為 ROADMAP R-15，完成後才改成已根治。
