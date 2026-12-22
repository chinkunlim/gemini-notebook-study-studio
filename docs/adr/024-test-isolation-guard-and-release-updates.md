# ADR-024：測試隔離守衛、設定預設路徑讀環境變數、依版本標籤更新與用 backup API 回復

- **狀態**：Accepted <!-- Proposed | Accepted | Superseded by ADR-NNN -->
- **日期**：2026-12-02
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 背景與問題

第五輪審查（SPEC-034）：55 個測試檔的設定預設指向真實登入資料夾，加入課程預覽的測試實際嘗試連線 Google；update.sh 拿 main 最新而非發布版本；回復演練發現用複製檔案還原會被 WAL 檔蓋回。

## 2. 評估過的方案

| 方案 | 優點 | 缺點 |
|---|---|---|
| A：每個測試自己傳暫存路徑 | 不需要全域守衛 | 55 個檔案要改，新測試容易忘；擋不住網路 |
| B：套件層級守衛＋預設讀環境變數（採用） | 一處設定、所有測試自動隔離，也擋網路 | 必須用 -t . 載入測試 |

## 3. 決策與理由

1) 測試一律以 tests 套件載入（discover -s tests -t .），tests/__init__.py 在任何測試前把 DATA_DIR、NOTEBOOKLM_HOME 指向暫存資料夾、不讀專案 .env、擋掉非本機連線（NBS_ALLOW_NETWORK=1 可放行）。2) AppConfig 的 data_dir、notebooklm_home 預設值改為建立時讀環境變數，load_config 照舊明確傳入，正式環境不變。3) update.sh 預設快轉到最新版本標籤，--main 才拿 main。4) 回復資料庫一律用 SQLite backup API（db-restore），先保留目前的資料庫；不直接複製檔案。

## 4. 影響與代價

測試不會再用到真實帳號、額度、雲端資料或真實 DATA_DIR；需要網路的測試必須用 fake。以 python -m unittest discover -s tests（沒有 -t .）執行時守衛不會載入——設定檔、CI 與框架腳本都已改為 -t .，並有測試檢查。發版後要推送標籤，更新才會拿到。

## 相關文件

- [ISSUE-094](../known-issues/094-tests-used-real-sign-in.md)
