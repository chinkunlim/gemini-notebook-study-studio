# ISSUE-100：匯入檔可塞入解壓縮炸彈、未列出的項目與惡意資料表名稱

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-02
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

匯入先把整個壓縮檔解開才檢查；每個檔案整份讀進記憶體算雜湊；路徑穿越與 symlink 雖被 tarfile 擋下，但以 500 錯誤呈現；匯入資料庫的資料表名稱直接放進 SQL。

- **錯誤訊息**：`OutsideDestinationError: 'data/../../escaped.txt' would be extracted to ...`（500）
- **重現步驟**：用特製的匯出檔（路徑穿越、symlink、超大檔、含引號的資料表名稱）呼叫 data-import
- **影響範圍**：從下載項目匯入來路不明的匯出檔時，可能塞滿磁碟或記憶體

## 2. 根本原因

_extract_verified 先 extractall 再比對 manifest；hashlib 對 read_bytes()；只捕捉 ValueError；識別字用 f-string 雙引號但沒有跳脫內嵌引號。

## 3. 修正或規避方式

解開前逐項比對 manifest（只接受列出的一般檔案、大小必須相同、總量不超過可用空間一半），只解開這些項目；分塊計算 SHA-256；tarfile 與 OS 錯誤轉成 InvalidInputError（400）；SQL 識別字以 "" 跳脫。bandit 掃描只剩已確認安全的 urlopen。（相關程式碼註解加 `Refs: ISSUE-100`）

## 4. 防回歸

tests/test_data_transfer.py test_s2_unsafe_entries_are_refused_before_unpacking、test_hostile_table_names_cannot_inject_sql
