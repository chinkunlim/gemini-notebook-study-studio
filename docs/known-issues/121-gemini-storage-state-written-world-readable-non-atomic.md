# ISSUE-121：Gemini 每次結束都把整個 Chrome 設定檔的 cookie 寫進 storage_state.json，非原子寫入、權限 644

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-23
- **Agent**：`claude-code`
- **任務**：`TASK-002`
- **相關紀錄**：ISSUE-120、ADR-030

## 1. 現象

`browser_session._teardown_driver_session` 每個工作結束都呼叫 `_sync_storage_state` → `CdpBrowserContext.storage_state(path=...)`，用 `Network.getAllCookies` 取出這個 Chrome 設定檔**所有網站**的 cookie，直接 `open(path, "w")` 寫入。

- **錯誤訊息**：無
- **重現步驟**：跑一次筆記生成後 `ls -l DATA_DIR/state/gemini_profile/storage_state.json`，權限依 umask，通常是 `-rw-r--r--`。
- **影響範圍**：同機其他使用者可讀到 Google 等登入 cookie；寫到一半中斷會留下壞掉的 JSON；讀不到 cookie 時會用空清單蓋掉原本的檔案。違反 RULE-CODE-091（憑證檔 600、先寫暫存再驗證）。

## 2. 根本原因

ISSUE-107 新寫的 CDP 相容層照 Playwright 介面實作 `storage_state`，但沒有沿用 `auth_runtime.confirm_signed_in` 已有的 `ensure_private_dir` + `chmod 600` 做法，也沒有原子寫入。

## 3. 修正或規避方式

- `cdp_page._write_private_json`：同資料夾 `mkstemp`（建立即 600）→ 寫入、`fsync` → 重新解析確認是合法 JSON → `chmod 600` → `os.replace`；失敗就刪掉暫存檔。
- 讀不到任何 cookie 時不寫檔，保留原本的檔案。
- `_sync_storage_state` 先 `ensure_private_dir`（700）。
- 程式碼註解：`Refs: ISSUE-121`。

## 4. 防回歸

- `tests/gemini/test_cdp_robustness.py::CdpStorageStateTest::test_storage_state_file_is_private_and_atomic`
