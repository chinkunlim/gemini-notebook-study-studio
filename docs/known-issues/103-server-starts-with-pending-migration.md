# ISSUE-103：伺服器在資料庫還沒遷移時照常啟動，新功能的 API 回 500

- **狀態**：🟡 已規避 (Mitigated)
- **發現日期**：2026-12-16
- **Agent**：`claude-code`
- **任務**：`SPEC-044`

## 1. 現象

SPEC-044 合併後只重新啟動網頁伺服器，沒有跑 `scripts/update.sh`。伺服器正常啟動，但 `GET /api/focus-sessions/summary` 一律回 500，ESP32 完成的專注輪也存不進去（Bridge 重試 3 次後放棄，當天有兩輪因此遺失）。

- **錯誤訊息**：`sqlalchemy.exc.OperationalError: (sqlite3.OperationalError) no such table: focus_sessions`
- **重現步驟**：在真實資料庫停在 `f2a3b4c5d6e7` 時啟動含 SPEC-044 的程式，打開首頁的「專注習慣」卡片或呼叫 `GET /api/focus-sessions/summary`
- **影響範圍**：所有依賴新資料表的功能；舊功能不受影響，所以重啟後看起來一切正常，直到新功能被用到才出錯

## 2. 根本原因

網頁伺服器啟動時不會執行或檢查 Alembic 遷移；遷移只在 `scripts/update.sh`（先停伺服器、備份、`alembic upgrade head`）裡執行。只重啟伺服器時，程式已經是新版、資料庫還是舊版，啟動過程也沒有任何提示。另外，Study Studio 由 LaunchAgent `local.gemini-notebook-study-studio.web` 常駐，`update.sh` 會因伺服器仍在執行而停止，必須先 `launchctl bootout`。

## 3. 修正或規避方式

規避：含新遷移的程式更新後，一律執行

```bash
launchctl bootout gui/$(id -u)/local.gemini-notebook-study-studio.web
./scripts/update.sh --no-pull
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/local.gemini-notebook-study-studio.web.plist
```

2026-12-16 依此把真實資料庫升到 `a1b2c3d4e5f6`（備份在 `DATA_DIR/backups/db-20261216-223818/`），API 恢復正常。

待根治：伺服器啟動時比對資料庫版本與 Alembic head，不一致就在日誌與 `doctor` 明確警告（或拒絕啟動）。

## 4. 防回歸

目前只有 `scripts/db_migration_check.py`（證明遷移套得上真實資料的複本），沒有防止「忘了遷移」的測試；根治時補上啟動版本檢查的測試。
