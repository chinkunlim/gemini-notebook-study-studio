# ISSUE-102：ESP32 Companion 在沒開 Bridge 時讓瀏覽器主控台出現連線錯誤，CI 端到端測試失敗

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-14
- **Agent**：`claude-code`
- **任務**：`SPEC-038`

## 1. 現象

網頁一打開就連 ws://127.0.0.1:8765；沒開 Bridge 時連線被拒，瀏覽器在主控台留下錯誤。CI 的 test_every_page_settles_without_errors 規定不能有主控台錯誤，自 2026-12-13（3447cb9）起連續失敗；本機因為開著 Bridge 而全部通過。

- **錯誤訊息**：`console: WebSocket connection to 'ws://127.0.0.1:8765/' failed: Error in connection establishment: net::ERR_CONNECTION_REFUSED`
- **重現步驟**：關掉 Companion Bridge（`lsof -iTCP:8765` 沒有東西），執行 `uv run python -m unittest tests.e2e.test_first_run_e2e`；或在 GitHub Actions 的 e2e 工作看到同一個失敗
- **影響範圍**：沒有 ESP32 裝置的使用者，每次打開網頁主控台都有錯誤，且每 1.5～10 秒重試一次；CI 從 3447cb9 起一直紅燈（功能本身不受影響）

## 2. 根本原因

WebSocket 連線失敗的錯誤由瀏覽器自己寫進主控台，JavaScript 的 onerror 擋不掉；原設計（SPEC-038 R2）假設「安靜重試」就不會出錯，而且只在開著 Bridge 的開發機上驗證過。

## 3. 修正或規避方式

studio-companion.js 預設不連線，改由設定頁的「同步 ESP32 桌面裝置」開關（偏好設定 companion，預設 off）啟用；關閉時關掉連線並停止重試。程式碼註解已標 `ISSUE-102`。透過 MCP／HTTP 也能開啟：`set_ui_preferences` 或 `PUT /api/preferences` 設 `companion` 為 `true`。

## 4. 防回歸

tests/js/companion.test.mjs S7（載入不連線、開啟才連、關閉後不重試）；tests/e2e/test_first_run_e2e.py 在沒有 Bridge 的 CI 上不再有主控台錯誤。
