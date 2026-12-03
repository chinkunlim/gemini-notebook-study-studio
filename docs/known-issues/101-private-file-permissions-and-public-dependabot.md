# ISSUE-101：.env、資料庫與資料夾權限過寬；匯出檔會一直累積；公開 repo 的 Dependabot PR 會被下次發布覆蓋

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-02
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

.env 644、app.db 644、DATA_DIR 755；DATA_DIR/exports 的完整匯出（可能含登入資料）沒有保留期限；公開 repo 出現 Dependabot PR，但每次發布都會用私人 repo 的檔案取代。

- **錯誤訊息**：（無錯誤訊息；權限 644/755）
- **重現步驟**：stat .env、DATA_DIR/db/app.db、DATA_DIR
- **影響範圍**：同一台電腦的其他帳號可讀取設定與學習資料；匯出檔長期留存

## 2. 根本原因

建立檔案時沿用預設 umask；匯出功能沒有清理；發布流程把 dependabot.yml 一起帶到公開 repo。

## 3. 修正或規避方式

網頁伺服器啟動時把 .env 與資料庫檔設為 600、DATA_DIR 設為 700；每週檢查把超過 30 天的匯出移到 deleted/exports；公開副本不含 dependabot.yml（安全警示照常）。（相關程式碼註解加 `Refs: ISSUE-101`）

## 4. 防回歸

tests/test_data_transfer.py test_old_exports_move_to_deleted_and_files_are_private；tests/test_publish_public.py 檢查 dependabot.yml 不在公開副本
