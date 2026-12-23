# ISSUE-095：複製備份檔取代 app.db 的還原會被 WAL 檔蓋回

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-02
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

回復演練：把更新前的備份複製回 app.db 後，資料庫仍是更新後的版本與資料。

- **錯誤訊息**：回復後 migration 仍是 f2a3b4c5d6e7、課程 0 門（預期 e1f2a3b4c5d6、1 門）
- **重現步驟**：uv run python scripts/rollback_drill.py（改用 db-restore 之前的版本）
- **影響範圍**：依 README 舊步驟還原的使用者會以為已回復，其實資料沒有回來

## 2. 根本原因

資料庫是 WAL 模式，app.db 旁邊的 app.db-wal 在下次開啟時被重播到複製回來的檔案上。SPEC-033 寫的還原步驟（複製檔案）因此無效。

## 3. 修正或規避方式

新增 db-restore 指令與 services/db_restore.py，用 SQLite backup API 寫回（經由連線，WAL 一併處理），並先把目前的資料庫保留到 backups/；還原步驟改用這個指令。（相關程式碼註解加 `Refs: ISSUE-095`）

## 4. 防回歸

- `tests/test_rollback_drill.py::RollbackTest::test_restore_through_backup_api_survives_wal_and_keeps_a_copy`
- `tests/test_rollback_drill.py::RollbackTest::test_drill_script_passes`

原紀錄（2026-12-23 前）：tests/test_rollback_drill.py（留著未寫入的 -wal 時仍正確還原；rollback_drill.py 全程演練）

## 相關文件

- [SPEC-034](../specs/034-fifth-review-fixes.md)
