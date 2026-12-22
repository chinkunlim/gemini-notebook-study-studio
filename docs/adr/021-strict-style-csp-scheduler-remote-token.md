# ADR-021：主畫面 style-src 'self'（data-style）、背景工作單一排程器、遠端連線 token

- **狀態**：Accepted <!-- Proposed | Accepted | Superseded by ADR-NNN -->
- **日期**：2026-12-02
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 背景與問題

2026-12-01 多角色審查（SPEC-031）：主畫面仍允許 style-src 'unsafe-inline'；背景工作各自開執行緒（資料夾同步）而且新增的每週資料庫檢查沒有地方放；用 Tailscale 從手機連線時，伺服器只靠 Host 白名單保護。

## 2. 評估過的方案

| 方案 | 優點 | 缺點 |
|---|---|---|
| A：data-style＋CSSOM 套用（採用） | 與原本 inline style 優先順序完全相同；JS 切換顯示不受影響 | 多一支 head 腳本；屬性需在白名單內 |
| B：靜態樣式改 utility class＋!important | 不需腳本 | !important 會壓過 JS 的 el.style.display，彈窗打不開 |
| C：維持 style-src 'unsafe-inline' | 不用改 | 注入的 style= 仍可載入外部 CSS |

## 3. 決策與理由

(1) 275 個 style= 改成 data-style=，由 head 裡的 studio-styles.js 以 CSSOM（el.style.setProperty）套用，只接受頁面用到的屬性、拒絕 url()/@import；動態產生的 <style> 改用 constructed stylesheet（CSSStyleSheet + adoptedStyleSheets）。主畫面 CSP 改為 style-src 'self'。替代方案：把靜態樣式改成 utility class（!important 會讓 JS 的 el.style.display 失效，不採用）、nonce（靜態檔無法使用）。(2) services/background_scheduler.py 一個執行緒跑所有週期工作，長週期工作把上次執行時間記在 DATA_DIR/state/scheduler.json，重啟不會提早重跑；新功能用組合（服務物件），不再增加 mixin。(3) 設定 HTTP_API_TOKEN 後，Host 不是 127.0.0.1/localhost 的請求必須帶 Bearer token 或 nbs_token cookie（?token= 換 HttpOnly cookie）；用 Host 判斷而非來源 IP，因為 tailscale serve 從 127.0.0.1 轉發。

## 4. 影響與代價

網頁不能再寫 style=、不能建立 <style>；樣式要寫 data-style 或 class。e2e 測試會擋 CSP 違規（曾抓到自訂配色用 <style> 失效）。背景工作一律註冊到排程器。token 只保護遠端主機名稱；本機使用不受影響。

## 相關文件

- [ADR-012](012-note-studio-phase1-markdown-pipeline.md)
- [SPEC-032](../specs/032-strict-review-hardening.md)
- [SPEC-037](../specs/037-eighth-review-hardening-and-ux.md)
