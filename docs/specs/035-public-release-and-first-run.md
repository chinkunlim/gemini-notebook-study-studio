# SPEC-035：第六輪審查修正與公開版發布（去識別化、第一次使用、權限、公開 repo）

- **狀態**：Implemented <!-- Draft | Approved | Implemented | Deprecated -->
- **日期**：2026-12-02
- **相關任務 / ADR**：2026-12-02 第六輪審查（使用者：「把所有問題修復，然後把這個有公開資料的變成 private，然後再開一個 public 的 repo」；授權 MIT、名稱 gemini-notebook-study-studio、每次發版同步、程式＋文件）／ADR-025／ISSUE-096、ISSUE-097

## 1. 目標

公開的 repo 曾含使用者信箱、名字縮寫與真實修課資料。原 repo 改為私人並保留完整歷史；另開公開 repo `gemini-notebook-study-studio`，只放經去識別化、測試通過的發布版本。同時修正新使用者第一次打開會遇到的問題。

## 2. 使用情境

- 陌生人從 GitHub 下載公開版，第一次打開網頁、沒有課程、還沒登入。
- 使用者發布新版本（`agentctl finish --tag`），同一個版本自動出現在公開 repo，示範頁跟著更新。

## 3. 需求

- **必須 (Must)**：
  - **R1 範例設定不含個資**：`.env.example` 只放範例值。
  - **R2 中性預設名稱**：網頁不寫死任何人名或縮寫；沒設定名稱時頭像顯示「學」、側欄「我的學習」、問候不帶名字。
  - **R3 空狀態**：沒有課程時，弱點複習、今日打卡等區塊顯示說明與「加入課程」，不停在「讀取中…」。
  - **R4 尚未登入**：`GET /api/notebooklm/quota` 未登入時回 200 `{"signed_in": false}`（不在主控台產生錯誤），網頁顯示「尚未登入 Gemini Notebook」與登入按鈕；MCP 同樣回報。
  - **R5 登入資料夾權限**：`NOTEBOOKLM_HOME` 內所有資料夾 700、檔案 600，伺服器啟動與登入後自動修正。
  - **R6 README 正確**：頁面數量等數字與程式一致，由測試比對。
  - **R7 公開版發布**：`scripts/publish_public.py` 從某個版本標籤匯出：排除任務卡、交接、Agent 入口與規劃文件；把真實課程與個資換成虛構範例；掃描禁用字樣（信箱、使用者名稱、真實課程）；在匯出目錄跑完整測試；全部通過才推送到公開 repo 並建立同名標籤與 Release。
  - **R8 示範頁由 CI 產生**：公開 repo 用 GitHub Actions 建置並部署示範頁，不再提交 1.4 MB 的產生檔。
  - **R9 授權**：公開 repo 附 MIT LICENSE；README 說明本工具使用非官方的 Gemini Notebook 介面，以及文獻下載須遵守所屬機構授權與著作權。
- **不做 (Out of scope)**：改寫私人 repo 的 git 歷史。

## 4. 介面 / API

- `GET /api/notebooklm/quota`：未登入 → `200 {"signed_in": false, "detail": "..."}`。
- `uv run python scripts/publish_public.py vX.Y.Z [--dry-run]`。

## 5. 驗收標準

- [x] **S1** Given `.env.example` 與網頁原始檔，Then 沒有信箱與「LK」。
- [x] **S2** Given 全新安裝（無課程、未登入），When 打開每個頁面，Then 沒有「讀取中…」殘留、主控台沒有錯誤，額度區顯示登入提示。
- [x] **S3** Given 登入資料夾有 755 資料夾與 644 檔案，When 修正權限，Then 全部變成 700／600。
- [x] **S4** Given README，Then 頁面數與工作台項目數和程式一致。
- [x] ~~S5~~（由 ADR-027 取代：開發已搬至公開 repo，已移除 `scripts/publish_public.py`）
- [x] ~~S6~~（由 ADR-027 取代：開發已搬至公開 repo，直接在公開 repo 執行完整測試）
- [x] **S7** Given 公開 repo 的 workflow，Then 有建置並部署示範頁的 Pages 工作。

## 6. 未決問題

- 無。
