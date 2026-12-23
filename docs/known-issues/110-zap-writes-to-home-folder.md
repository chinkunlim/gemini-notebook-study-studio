# ISSUE-110：OWASP ZAP 第一次執行時把設定與外掛寫到使用者家目錄

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-14
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

scripts/test_tools.py run zap 後出現 ~/Library/Application Support/ZAP（414 個檔案），跑出專案外

- **錯誤訊息**：ZAP 啟動 log：`INFO org.parosproxy.paros.Constant - Creating directory /Users/<使用者>/Library/Application Support/ZAP/plugin`
- **重現步驟**：`uv run python scripts/test_tools.py run zap -- -cmd -version`（修正前）
- **影響範圍**：違反核心規則 8（不污染主機）與「資料和程式分開」；多個專案共用同一個 ZAP 設定。修正後實測：家目錄不再出現 ZAP 資料夾，資料在 `.tools/zap-home/`

## 2. 根本原因

ZAP 預設把 home 目錄放在使用者家目錄；腳本下載到 .tools/ 時沒有一併指定 ZAP 的 -dir 參數

## 3. 修正或規避方式

新增 tool_args()：執行 ZAP 時預設加 -dir .tools/zap-home（使用者自己傳 -dir 時不覆蓋）；當次產生的資料夾移到垃圾桶（相關程式碼註解加 `Refs: ISSUE-110`）

## 4. 防回歸

tests/test_test_tools.py::ManifestTest::test_zap_keeps_its_home_inside_tools
