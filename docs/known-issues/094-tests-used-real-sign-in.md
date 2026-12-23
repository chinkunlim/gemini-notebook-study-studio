# ISSUE-094：測試使用使用者真實的 Gemini Notebook 登入資料夾並嘗試連線 Google

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-02
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

斷網跑測試時，test_new_course_folders 的預覽測試嘗試連線 Google 12 次；79 個測試檔有 55 個的設定指向 ~/.config/gemini-notebook-study-studio。

- **錯誤訊息**：`tests must not reach the network (tried 142.251.170.100:443)`（加守衛後）；守衛前為實際連線
- **重現步驟**：在這台 Mac（有 ~/.config/gemini-notebook-study-studio）斷網執行測試，記錄對外連線
- **影響範圍**：測試可能用使用者的真實帳號、額度與雲端筆記本；也可能讀寫真實 DATA_DIR

## 2. 根本原因

AppConfig.notebooklm_home 的預設值寫死真實資料夾；測試多半不傳這個參數；加入課程預覽會讀額度，於是用了真實登入狀態。CI 上沒有這個資料夾，所以 CI 從沒發現。

## 3. 修正或規避方式

測試守衛（tests/__init__.py）把 NOTEBOOKLM_HOME、DATA_DIR 指向暫存資料夾並擋掉對外連線；預設值改讀環境變數（ADR-024）。（相關程式碼註解加 `Refs: ISSUE-094`）

## 4. 防回歸

- `tests/test_test_isolation.py::TestIsolationTest::test_outbound_connections_are_blocked`
- `tests/test_test_isolation.py::TestIsolationTest::test_default_paths_are_temporary`
- `tests/test_test_isolation.py::TestIsolationTest::test_no_test_hard_codes_the_real_sign_in_folder`

原紀錄（2026-12-23 前）：tests/test_test_isolation.py（對外連線被擋、預設路徑是暫存、沒有測試寫死真實資料夾、測試指令含 -t .）

## 相關文件

- [SPEC-034](../specs/034-fifth-review-fixes.md)
