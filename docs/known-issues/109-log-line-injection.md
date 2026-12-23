# ISSUE-109：使用者提供的字串含換行時可在文字 log 偽造出一整行

- **狀態**：🔴 未解決 (Open)
- **發現日期**：2026-12-14
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

用 config/logging_setup.py 的 LOG_FORMAT 記錄含換行的課程名稱，輸出多出一行看起來完全真實的 ERROR（含時間、等級、run id、模組位置）

- **錯誤訊息**：實測輸出（第二行是偽造的）：
  ```
  2026-12-14 15:51:18,586 INFO    [-] demo:<module>:8 - register course name=生物
  2026-12-14 09:00:00,000 ERROR   [ffffffff] fake:forged:1 - forged line
  ```
- **重現步驟**：建立 `logging.StreamHandler` 並套用 `config/logging_setup.py` 的 `LOG_FORMAT`，執行 `logger.info("register course name=%s", "生物\n2026-12-14 09:00:00,000 ERROR   [ffffffff] fake:forged:1 - forged line")`
- **影響範圍**：`DATA_DIR/logs/app.log`、`errors.log` 與終端機輸出；分析問題時可能被誤導，安全事件可被假造或掩蓋（OWASP Top 10 A09）。使用者可控制的字串包括課程資料夾名、講義與課本檔名、文獻標題、遠端筆記本標題

## 2. 根本原因

logging.Formatter 不轉義訊息中的換行與控制字元；程式用 %s 直接記錄使用者可控制的字串（例：services/course_onboarding.py:137 記錄講義檔名）；沒有中央轉義過濾器

## 3. 修正或規避方式

尚未修正。依 TEMPLATE_FEEDBACK C17「log 規格」第 5 點：中央過濾器轉義 \r、\n 與控制字元並限制欄位長度，另寫結構化 app.jsonl（ROADMAP R-14）（相關程式碼註解加 `Refs: ISSUE-109`）

## 4. 防回歸

尚未建立。修正時加測試：課程名稱含 `\n`、`\r` 時輸出仍是一行，且換行被轉義（ROADMAP R-14）。
