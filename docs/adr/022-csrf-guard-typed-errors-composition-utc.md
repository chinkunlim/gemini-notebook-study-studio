# ADR-022：請求防護（CSRF 與大小上限）、例外類型對應狀態碼、共用組裝、資料庫時間一律 UTC

- **狀態**：Accepted <!-- Proposed | Accepted | Superseded by ADR-NNN -->
- **日期**：2026-12-02
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 背景與問題

第三輪嚴格審查（SPEC-032）發現：23 個沒有 body 的 POST 可被其他網站的表單觸發；錯誤靠 ValueError 字串判斷狀態碼；api.py 與 mcp_server.py 各自組裝服務；資料庫時間有的有時區有的沒有。

## 2. 評估過的方案

| 方案 | 優點 | 缺點 |
|---|---|---|
| A：CSRF token（表單隱藏欄位或雙重 cookie） | 不依賴瀏覽器標頭 | 所有 fetch 與 MCP／Open WebUI 呼叫都要改；本機單人使用不值得 |
| B：Origin／Sec-Fetch-Site 檢查（採用） | 不改呼叫端；非瀏覽器用戶端照常 | 依賴現代瀏覽器送標頭（Chrome/Safari/Firefox 都有） |

## 3. 決策與理由

1) 純 ASGI RequestGuardMiddleware：Origin（null 視為跨站）或 Sec-Fetch-Site 判斷跨站，非安全方法一律 403；JSON 2 MB、上傳 100 MB 以串流位元組計算回 413；沒有 Origin 的非瀏覽器用戶端（Open WebUI 伺服器端、curl、MCP）照常。2) InvalidInputError/NotFoundError/ConflictError 同時繼承 StudioError 與 ValueError，status_for 對應 404/409，InvalidInput 保留路由原本的 400/422，舊呼叫端不受影響。3) entrypoints/composition.py 的 build_core_services 供 HTTP 與 MCP 共用。4) UTCDateTime TypeDecorator：寫入轉 UTC、讀出帶 UTC 時區。5) 冪等鍵綁定請求內容雜湊並存資料庫；GZip 放最外層，冪等層才看得到完整回應。

## 4. 影響與代價

跨站表單與 null origin 無法改資料；錯誤碼可預期；新增服務只改一處；時間比較不再混用 naive/aware。代價：中介層順序有依賴（GZip 必須最外層，測試鎖住）；舊資料的 naive 時間讀出時視為 UTC。

## 相關文件

- [ISSUE-083](../known-issues/083-csrf-bodyless-post.md)
- [SPEC-033](../specs/033-fourth-review-fixes.md)
