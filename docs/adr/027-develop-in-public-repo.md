# ADR-027：開發搬到公開 repo，私人 repo 封存

- **狀態**：Accepted <!-- Proposed | Accepted | Superseded by ADR-NNN -->
- **日期**：2026-12-05
- **Agent**：`antigravity`
- **任務**：`-`

## 1. 背景與問題

原本依 ADR-025 採取「私人 repo（`notebooklm-batch-studio`）開發、每次發版再透過 `scripts/publish_public.py` 去識別化發布到公開 repo（`gemini-notebook-study-studio`）」。但雙 repo 維護成本高，且公開版已完成去識別化與全新安裝環境建置（v0.1.5），使用者決定將私人 repo 封存為個人紀錄，今後所有開發與發版直接在公開 repo 進行。

## 2. 評估過的方案

| 方案 | 優點 | 缺點 |
|---|---|---|
| A：維持雙 repo（私人開發＋腳本發布） | 私人歷史與任務卡隔離 | 需維護兩套工作目錄與發布腳本，日常修改無法直接反映於公開版 |
| B：開發搬到公開 repo，私人 repo 封存（採用） | 單一開發與發版來源，流程單純；直接使用 `agentctl finish --tag` 與 `gh release create` | 本機工作紀錄（`.agents/tasks/`、`.agents/handoff/`、`.agents/conversations/`）與 Agent 入口檔需透過 `.gitignore` 隔離，範例與測試仍須維持去識別化 |

## 3. 決策與理由

自 v0.1.5 起，所有開發與發版統一在公開 repo `chinkunlim/gemini-notebook-study-studio` 進行，私人 repo `notebooklm-batch-studio` 封存不再開發或讀取：
1. **發版流程**：改用 `python3 scripts/agentctl.py finish --tag --bump patch`，經使用者明確同意後推送 `main` 與標籤，再以 `python3 scripts/release_tag.py notes vX.Y.Z > notes.md && gh release create vX.Y.Z --notes-file notes.md` 建立 GitHub Release。
2. **本機檔案隔離**：`agentctl sync` 產生的入口檔（`.cursor/`、`.windsurf/`、`.github/copilot-instructions.md`、`CLAUDE.md`、`GEMINI.md`）與個人工作紀錄維持在 `.gitignore` 中，不納入公開版 git 追蹤。
3. **舊發布腳本處置**：`scripts/publish_public.py` 依賴私人設定檔且不再需要，待使用者決定刪除或標示停用。

## 4. 影響與代價

- **正面影響**：消除私人與公開 repo 之間的同步落差，發版步驟簡化。
- **代價與注意事項**：開發過程直接面向公開歷史，所有 commit、文件、測試與範例皆不可包含真實個人資料、真實課程或機密設定；ADR-025 標記為 `Superseded by ADR-027`。
- **同步修改處**：更新 `docs/ROADMAP.md` §1 發版說明、`.gitignore` 排除各工具入口檔。

## 相關文件

- [SPEC-035](../specs/035-public-release-and-first-run.md)
- [SPEC-037](../specs/037-eighth-review-hardening-and-ux.md)
- [ISSUE-096](../known-issues/096-personal-data-in-public-repo.md)、[ISSUE-098](../known-issues/098-public-copy-shared-data-folder.md)（原本靠 publish_public.py 的防回歸改由 `tests/test_public_repo_hygiene.py` 檢查）
