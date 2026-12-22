# ADR-019：主畫面 CSP 拿掉 script-src 'unsafe-inline'：事件改用 data-on-* 受限解析

- **狀態**：Accepted <!-- Proposed | Accepted | Superseded by ADR-NNN -->
- **日期**：2026-12-01
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 背景與問題

主畫面有 249 個 inline on* 事件與 1 段 inline <script>，CSP 只能允許 script-src 'unsafe-inline'；只要有一處忘了跳脫，資料就能變成程式碼（2026-12-01 審查）。

## 2. 評估過的方案

| 方案 | 優點 | 缺點 |
|---|---|---|
| A：data-on-* ＋受限解析（採用） | 靜態檔可用、不需 eval、新舊寫法幾乎一對一、可測試（S3 檢查函式存在） | 屬性裡不能寫運算式，要改成具名小函式（共 9 個） |
| B：CSP nonce／hash | 不必改 249 個事件 | inline 事件屬性不能用 nonce；hash 要每個字串各算一次，動態產生的 HTML 無法列舉 |

## 3. 決策與理由

所有事件改寫成 data-on-click／change／input／keydown／submit，由 studio-actions.js 事件委派、以受限文法解析（只允許「函式名(字面值、this.value／checked／dataset.x、event)」與 event.stopPropagation／preventDefault），不使用 eval／new Function；只呼叫頁面自己定義的全域函式（瀏覽器內建 [native code] 一律拒絕）；data-on-key 篩選按鍵。主畫面 CSP 改為 script-src 'self'。程式產生的獨立 HTML（心智圖、報告檢視、離線測驗）保留 inline script，改帶 ARTIFACT_DOCUMENT_CSP（form-action 'none'、connect-src 'self'）。style-src 'unsafe-inline' 保留（style= 不能執行程式）。替代方案：nonce（每次回應動態產生、靜態檔無法使用）、換前端框架（違反 ADR-008）、維持現狀（XSS 防線只剩跳脫）。

## 4. 影響與代價

新寫的 HTML 不能再用 onclick=，要用 data-on-*，呼叫的函式要用 function 宣告；tests/test_strict_csp.py 會擋 inline 事件、inline script 與呼叫不存在的函式。運算式（a + 1、物件屬性呼叫）不能寫在屬性裡，要寫成具名小函式。

## 相關文件

- [ADR-012](012-note-studio-phase1-markdown-pipeline.md)
- [ADR-013](013-local-security-model.md)
- [ISSUE-080](../known-issues/080-batch-register-button-quote-break.md)
- [SPEC-030](../specs/030-strict-csp-maintainability-and-ux-walkthrough.md)
- [SPEC-031](../specs/031-multi-role-optimization.md)
- [SPEC-032](../specs/032-strict-review-hardening.md)
- [SPEC-037](../specs/037-eighth-review-hardening-and-ux.md)
