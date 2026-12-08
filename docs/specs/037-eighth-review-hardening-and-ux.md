# SPEC-037：第八輪審查強化、UX 引導與技術債歸零

- **狀態**：Implemented <!-- Draft | Approved | Implemented | Deprecated -->
- **日期**：2026-12-08
- **相關任務 / ADR**：ADR-019, ADR-021, ADR-027

## 1. 目標

在正式投入日常使用並解鎖 `v0.2` 前，完成系統化體檢後剩餘的工程債歸零與體驗強化項目：
1. 補齊首次開箱「3 步驟快速開始」新手引導卡與 `QUOTA_WAIT` 即時倒數 UI。
2. 強化 `spec_trace.py` 結構化測試標記、拆分 CI 平行 E2E Job 並納入 `pnpm audit`。
3. 將剩餘 20 個 Mixin 全面重構為組合（Composition，`MAX_MIXINS = 0`）。
4. 將剩餘 55 個靜態 `.js` 檔全面納入 `// @ts-check` 與 `api.d.ts` 契約檢查（`MAX_OTHER_NOTES = 0`）。

## 2. 使用情境

- **首次使用者**：剛啟動全新安裝的公開版（尚未登入、尚未加入課程），打開首頁即可看到清楚的 3 步驟引導，一步步完成登入與第一門課建置。
- **批次生成等待中**：當 `QUOTA_WAIT` 發生時，頂部狀態列與批次頁能顯示明確的倒數時間，不必反覆猜測還要等多久。
- **開發者與 CI**：本機與 CI 跑得更快，前端 68 個 `.js` 檔全部受 TypeScript 嚴格檢查保護，Python 層無 Mixin 隱式耦合。

## 3. 需求

- **必須 (Must)**：
  - **R1 新手引導卡與 `QUOTA_WAIT` 倒數 UI**：遵守嚴格 CSP（`data-on-*`、`data-style`，不寫 inline script/style、不用原生對話框），新前端程式須開啟 `// @ts-check` 且單檔不超過 450 行。
  - **R2 `spec_trace.py` 結構化測試標記**：支援 `@spec SPEC-NNN S#`（或 `SPEC-NNN S#` 標記於函式／docstring），並向下相容既有測試檔。
  - **R3 CI 平行 E2E 與 `pnpm audit`**：`.github/workflows/ci.yml` 拆出 `e2e` 平行 job 執行 `tests/e2e/`，主 job 執行快速檢查與單元測試並加上 `pnpm audit`。
  - **R4 20 個 Mixin 改為組合**：依 `config` ➔ `adapters` ➔ `services` 順序將 20 個 `*Mixin` 改為顯式組合物件，保持公開 API 與既有測試 100% 相容，最終 `MAX_MIXINS = 0`。
  - **R5 前端 55 個 JS 檔全面 `// @ts-check`**：將所有 `entrypoints/static/*.js` 加入 `jsconfig.json` 並串接 `api.d.ts` 真實 schema，最終 `MAX_OTHER_NOTES = 0`。
- **可選 (Nice to have)**：無。
- **不做 (Out of scope)**：不變更既有 SQLite schema、不觸發真實 Google 帳號額度。

## 4. 介面 / API

- 無新增後端 HTTP 端點；前端重用 `/api/status`（`StatusResponse`）、`/api/courses`（`CourseSummaryResponse[]`）與 `/api/preferences`。

## 5. 驗收標準

- [ ] **S1** Given 新安裝或尚未完成前置步驟（未登入、無課程或無已完成產出），When 渲染首頁新手引導卡，Then 顯示 3 步驟完成狀態且支援收合與記憶偏好。
- [ ] **S2** Given `/api/status` 回傳 `quota_counts.quota_wait > 0` 與未來的 `quota_resume_at`，When 更新狀態顯示，Then 頂部佇列徽章顯示預計恢復倒數時間。
- [ ] **S3** Given 測試檔案含結構化標記 `@spec SPEC-037 S3`，When 執行 `scripts/spec_trace.py`，Then 精確辨識覆蓋狀態並退出碼為 0。
- [ ] **S4** Given `.github/workflows/ci.yml`，Then 定義平行 `e2e` job 並包含 `pnpm audit` 步驟。
- [ ] **S5** Given `src/notebooklm_batch_studio/`，Then `*Mixin` 類別數為 0 且 `tests/test_debt_ceilings.py` 的 `MAX_MIXINS = 0` 通過。
- [ ] **S6** Given `entrypoints/static/*.js`，Then 全部 68 個檔案皆以 `// @ts-check` 開頭、`tsc -p jsconfig.json` 通過，且 `scripts/js_global_check.py` 回報 0 個未型別提示（`MAX_OTHER_NOTES = 0`）。

## 6. 未決問題

- 無。
