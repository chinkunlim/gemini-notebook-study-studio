# ADR-025：開發 repo 改私人，公開版為每個版本去識別化後的單一 commit

- **狀態**：Superseded by ADR-027 <!-- Proposed | Accepted | Superseded by ADR-NNN -->
- **日期**：2026-12-02
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 背景與問題

第六輪審查（SPEC-035）發現公開 repo 含使用者信箱、名字縮寫與五門真實課程的代號與名稱，且 git 歷史已無法單純刪除。使用者決定：原 repo 改私人、另開公開 repo、MIT、每次發版同步、程式＋文件。

## 2. 評估過的方案

| 方案 | 優點 | 缺點 |
|---|---|---|
| A：改寫原 repo 歷史後繼續公開 | 只有一個 repo | 要強制推送、所有副本失效；之後一般 commit 仍可能再外流 |
| B：私人開發＋去識別化公開發布（採用） | 歷史不用改寫；每次發布都經掃描與測試 | 公開版只在發版時更新 |

## 3. 決策與理由

開發 repo（notebooklm-batch-studio）改為私人並保留完整歷史；公開 repo gemini-notebook-study-studio 只接收 scripts/publish_public.py 產生的發布版本：git archive 標籤 → 移除任務卡、交接、Agent 入口、規劃與範本筆記、產生的示範頁 → 真實課程代號與名稱換成虛構範例、網址換成公開 repo → 掃描禁用字樣 → 重建目錄樹並在副本跑完整測試 → 單一 commit、同名標籤、GitHub Release。示範頁改由公開 repo 的 Actions 建置部署（Pages workflow 只在 public repo 執行）。

## 4. 影響與代價

公開 repo 的歷史從乾淨版本開始，不必改寫私人歷史；個資不會再因一般 commit 外流。代價：公開版只在發版時更新；新增真實資料字樣時要加進 publish_public.py 的替換與禁用清單（掃描會擋下來）。外部貢獻要手動帶回私人 repo。

## 相關文件

- [ISSUE-096](../known-issues/096-personal-data-in-public-repo.md)
