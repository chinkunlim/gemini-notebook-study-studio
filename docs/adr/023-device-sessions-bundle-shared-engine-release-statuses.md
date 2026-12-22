# ADR-023：遠端裝置 session、script 合併、每個網址一個 engine、任務延後與等待驗收狀態

- **狀態**：Accepted <!-- Proposed | Accepted | Superseded by ADR-NNN -->
- **日期**：2026-12-02
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 背景與問題

第四輪審查（SPEC-033）：遠端只有一把共用 token 且直接存在 cookie；首頁 61 個 script；同一個 SQLite 檔有多達 18 組連線池；被使用者暫停的任務讓發版永遠卡住。

## 2. 評估過的方案

| 方案 | 優點 | 缺點 |
|---|---|---|
| A：每台裝置自己的 token（使用者手動發） | 不需要資料庫表 | 每加一台都要改 .env 並重啟；無法看到最後使用時間 |
| B：?token= 一次後發隨機 session（採用） | 使用者只記一把 token；可列出、個別撤銷 | 多一張表與遷移 |

## 3. 決策與理由

1) ?token= 登入時每台裝置產生隨機 session，cookie 只放 session、資料庫只存 SHA-256，可個別撤銷；Bearer token 仍給 API 用戶端；舊 token cookie 第一次使用時自動換成 session；錯誤 token 每來源 10 分鐘 10 次後 429。2) index.html 以 bundle:start/end 標記的一般 script 由伺服器依序合併成 /static/bundle.js?v=<hash>（不建置、不改原始檔），script 請求 61→4。3) create_db_engine 依網址快取，同一程序共用一組連線池（記憶體資料庫除外）。4) 任務卡加 deferred（不擋發版）與 waiting_user（擋 minor/major，不擋 patch）。

## 4. 影響與代價

弄丟手機只撤銷那一台；cookie 外洩不等於 token 外洩。合併後任何一支 script 頂層出錯會讓後面的停止（e2e 監聽 pageerror 把關）；新 script 必須放進標記區塊並維持順序。共用 engine 後測試不可刪掉仍在使用的資料庫檔。發版規則與 SPEC-031 R28 一致：v0.2 仍要等 TASK-036 #12/#13/#15。

## 相關文件

- [SPEC-034](../specs/034-fifth-review-fixes.md)
