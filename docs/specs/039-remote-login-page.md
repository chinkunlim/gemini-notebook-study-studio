# SPEC-039：遠端裝置登入頁面與撤銷 Cookie 防誤鎖

- **狀態**：Implemented <!-- Draft | Approved | Implemented | Deprecated -->
- **日期**：2026-12-13
- **相關任務 / ADR**：SPEC-031 R20, SPEC-033 R9, SPEC-034 R5

## 1. 目標

讓手機或遠端瀏覽器透過 Tailscale 連線且尚未登入（或剛被撤銷）時，看到友善的繁體中文登入頁（`POST` 表單輸入 Token，不把 Token 留在網址列），同時修正「裝置被撤銷後，瀏覽器仍帶著舊 `nbs_session` Cookie 發出背景請求而誤觸 10 分鐘 `429` 鎖定」的問題。

## 2. 使用情境

- **手機首次或被撤銷後開啟網站**：直接打開 `https://<mac>.ts.net/`，看到乾淨的中文登入頁，貼上 `HTTP_API_TOKEN` 送出後進入工作室，網址列乾淨無 `?token=`。
- **Mac 端撤銷手機**：手機在開著分頁的情況下被撤銷，即使背景輪詢或重新整理帶著舊 Cookie，也不會觸發 `429` 鎖定，且伺服器會清除失效 Cookie 並導引重新登入。

## 3. 需求

- **必須 (Must)**：
  - **R1 撤銷 Cookie 不計入猜測鎖定**：無效或已撤銷的 `nbs_session` Cookie 不應呼叫 `limiter.fail()`，並在拒絕回應中清除 `nbs_session` Cookie（`delete_cookie`）。僅錯誤的 `?token=`、`Authorization: Bearer` 或 `POST /_auth/login` 表單 Token 才計入 10 次失敗的 `429` 鎖定。
  - **R2 瀏覽器 HTML 登入頁與 `POST /_auth/login`**：非本機 `GET` 且 `Accept` 包含 `text/html`（排除 `/api/` 與 `/mcp`）的未認證請求，回傳 `401` 繁體中文 HTML 登入頁（嚴格 CSP，外部樣式 `/_auth/login.css`，無 inline script/style）。送出 `POST /_auth/login` 驗證正確後建立裝置 Session、設定 `nbs_session` Cookie 並 `303` 轉址回原路徑（防開放轉址，僅允許單斜線站內路徑）。
  - **R3 向下相容**：`?token=` 登入、`Authorization: Bearer`、JSON `401`（API 請求）與現有 `SPEC-031` / `SPEC-033` 測試行為完全保留。

## 4. 驗收場景（Scenarios）

- **S1（撤銷 Cookie 不誤觸 429）**：
  - **Given** 一台已登入的遠端裝置被撤銷
  - **When** 該裝置連續發送 15 次帶有已撤銷 `nbs_session` Cookie 的請求
  - **Then** 每次皆回傳 `401`（不會變成 `429`），回應清除 `nbs_session` Cookie，且之後帶正確 `?token=` 仍可立即重新登入。
- **S2（HTML 登入頁與 POST 登入）**：
  - **Given** 未登入的遠端瀏覽器（`Accept: text/html`）開啟 `/`
  - **When** 取得 `401` 登入頁、送出錯誤 Token、再送出正確 Token 至 `POST /_auth/login`
  - **Then** 初始頁面與錯誤送出回傳含中文表單與 `/_auth/login.css` 的 `401` HTML（錯誤時提示失敗並計入限流）；正確送出回傳 `303` 轉址並設定 `HttpOnly` `nbs_session` Cookie，不把 Token 放進網址列。
