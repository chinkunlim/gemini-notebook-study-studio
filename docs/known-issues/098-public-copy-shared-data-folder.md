# ISSUE-098：公開版預設資料夾與舊專案相同，clone 在同一層會讀寫舊資料

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-02
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

公開版 .env.example 與程式預設 DATA_DIR=../../projects-data/gemini-notebook-study-studio、NOTEBOOKLM_HOME=~/.config/gemini-notebook-study-studio，和私人專案完全一樣。

- **錯誤訊息**：（設定值相同，沒有錯誤訊息；匯入時會直接寫進舊專案的資料）
- **重現步驟**：在 ~/Desktop/projects 下 clone 公開版並照 README 安裝
- **影響範圍**：把公開版 clone 到舊專案旁邊的使用者，新舊兩邊會共用同一份資料

## 2. 根本原因

公開版由私人專案去識別化產生，只換了課程與個資，沒有換預設資料夾名稱。

## 3. 修正或規避方式

publish_public.py 把預設資料夾改成 gemini-notebook-study-studio；README 標題與 clone 指令改公開名稱；移除指向未公開檔案的連結。（相關程式碼註解加 `Refs: ISSUE-098`）

## 4. 防回歸

原本的 `tests/test_publish_public.py` 已隨 ADR-027 移除；預設資料夾名稱改由下列測試檢查。

- `tests/test_public_repo_hygiene.py::PublicRepoHygieneTest::test_public_defaults_and_readme_links`

## 相關文件

- [SPEC-036](../specs/036-data-export-import-and-seventh-review.md)
