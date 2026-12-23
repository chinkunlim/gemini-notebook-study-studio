# SPEC-041：手動勾選同步最終筆記至 Obsidian（iCloud Drive）

- **狀態**：Implemented <!-- Draft | Approved | Implemented | Deprecated -->
- **日期**：2026-12-13
- **相關任務 / ADR**：`docs/standards/env/icloud_rules.md`, 核心規則 13（三入口一致）

## 1. 目標

提供使用者完全手動掌控的「勾選同步筆記至 Obsidian / iCloud Drive」功能：只同步 `study/` 下 `03 Notes/` 內的最終 `.md` 筆記（`QA_Notes`、`NoteStudio`、`NotebookLM`），由使用者從清單勾選要同步的項目，**絕不做自動背景排程**，也**絕不同步資料庫、log 或暫存**。

## 2. 使用情境

- **手動勾選同步**：使用者在網頁「問答筆記」或「設計與自訂」打開「手動同步到 Obsidian」區塊，點「掃描可同步筆記」看到所有最終 `.md` 筆記清單，勾選想同步的幾篇後按下「同步勾選項目」，系統只增量複製已勾選的 `.md` 檔。
- **macOS 沙盒權限受限**：若伺服器程序沒有 `Mobile Documents/` 寫入權限而遇到 `PermissionError`，誠實回傳 `permission_denied=True` 與可複製的終端機 `rsync`／`cp` 指令，絕不假回報成功。

## 3. 需求

- **必須 (Must)**：
  - **R1 只掃描最終 `.md` 筆記（Output-Only）**：`list_sync_candidates(study_root, course_code=None)` 僅列出 `03 Notes/{QA_Notes,NoteStudio,NotebookLM}` 下的 `.md` 檔；嚴禁列出或複製 `.db`、`.log`、`state/`、`scratch/` 或原始 PDF。
  - **R2 路徑安全與增量勾選同步**：`sync_selected_notes(study_root, target_dir, rel_paths)` 必須驗證所有 `rel_paths` 皆位於 `study_root` 內且副檔名為 `.md`；僅複製目標不存在或內容有更新者。
  - **R3 誠實回報權限錯誤**：遇到 `PermissionError` 時回傳 `ok=False, permission_denied=True` 與終端機手動同步指令。
  - **R4 三入口一致**：提供 HTTP（`GET /api/obsidian/candidates`、`POST /api/obsidian/sync`）、MCP（`list_obsidian_sync_candidates`、`sync_notes_to_obsidian` 含 `confirm`）與 Web UI 勾選清單。
  - **R5 設定隔離**：預設目標路徑由 `.env` 的 `OBSIDIAN_SYNC_DIR` 讀取（`config` 層），不寫死個人路徑於程式碼中。

## 4. 驗收場景（Scenarios）

- **S1（清單只含最終 `.md` 筆記）**：
  - **Given** `study/` 內同時有 `03 Notes/QA_Notes/*.md`、`01 Materials/*.pdf` 與資料庫
  - **When** 呼叫 `GET /api/obsidian/candidates`
  - **Then** 回傳清單只包含 `03 Notes/` 下的 `.md` 檔，不含 PDF、log 或 DB。
- **S2（勾選同步與路徑防呆）**：
  - **Given** 清單有 2 份 `.md` 筆記
  - **When** 只勾選其中 1 份呼叫 `POST /api/obsidian/sync`
  - **Then** 目標資料夾只出現該 1 份 `.md`；若傳入 `../` 越界路徑則拒絕；第二次同步未修改檔案時 `skipped_count=1`。
- **S3（權限受限誠實回報與 MCP 保護）**：
  - **Given** 目標寫入拋出 `PermissionError`
  - **When** 執行同步
  - **Then** 回傳 `ok=False`、`permission_denied=True` 與 `fallback_commands`；MCP 寫入工具未傳 `confirm=True` 時拒絕執行。
- **S4（前端勾選清單介面）**：
  - **Given** 靜態前端與 HTML
  - **When** 執行 `tsc` 與前端工具鏈檢查
  - **Then** `studio-obsidian-sync.js` 型別檢查 0 錯誤且嚴格 CSP 合規。

## 相關文件

- [ISSUE-118](../known-issues/118-obsidian-sync-any-target-overwrites-vault-edits.md)
