# ISSUE-118：Obsidian 同步可寫到任意資料夾，且會蓋掉在 Obsidian 改過的筆記

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-23
- **Agent**：`claude-code`
- **任務**：`TASK-002`

## 1. 現象

SPEC-041 的手動同步（HTTP `POST /api/obsidian/sync`、MCP `sync_notes_to_obsidian`）接受任何 `target_dir`；同一份筆記第二次同步時，只要兩邊檔案大小不同或來源較新，就直接覆蓋 Vault 裡的檔案。

- **錯誤訊息**：無（靜默覆蓋）
- **重現步驟**：同步一份筆記 → 在 Obsidian 改這份筆記（大小改變）→ 再按一次同步，Obsidian 的修改不見；或在 `target_dir` 填 Vault 以外的路徑，檔案會寫到那裡。
- **影響範圍**：使用者在 Obsidian 寫的筆記被蓋掉、無法復原；任何能呼叫本機 API／MCP 的工具可把筆記寫到任意位置（ADR-013 的路徑規則沒有套用）。

## 2. 根本原因

1. `entrypoints/http/obsidian_sync.py`、`entrypoints/mcp_obsidian_sync.py` 把使用者給的 `target_dir` 直接 `Path(...).expanduser()` 使用，沒有限制在 `OBSIDIAN_SYNC_DIR` 內。
2. `services/obsidian_sync.py::_needs_copy` 只比大小與修改時間，分不出「Vault 的檔案是我們上次複製的舊版」還是「使用者在 Obsidian 改過」，兩種都當成要覆蓋。

## 3. 修正或規避方式

- 新增 `resolve_sync_target`：沒設定 `OBSIDIAN_SYNC_DIR` 就拒絕；`target_dir` 解析後（含 symlink）必須在 `OBSIDIAN_SYNC_DIR` 內，否則 HTTP 400／MCP 回 `error`。
- 新增 `DATA_DIR/state/obsidian_sync_manifest.json`，記錄每個目的檔上次由本程式寫入的 SHA-256。目的檔內容和來源相同 → 略過；和上次寫入的相同（使用者沒改）→ 更新；兩者都不同 → 列入 `conflicts`，不覆蓋。網頁同步訊息會列出這些檔案。
- 程式碼註解：`Refs: ISSUE-118`。

## 4. 防回歸

- `tests/test_obsidian_sync.py::ObsidianSyncSafetyTest::test_target_outside_configured_vault_is_rejected`
- `tests/test_obsidian_sync.py::ObsidianSyncSafetyTest::test_mcp_target_outside_vault_is_rejected`
- `tests/test_obsidian_sync.py::ObsidianSyncSafetyTest::test_note_edited_in_obsidian_is_reported_not_overwritten`
- `tests/test_obsidian_sync.py::ObsidianSyncSafetyTest::test_untouched_vault_copy_follows_source_update`
