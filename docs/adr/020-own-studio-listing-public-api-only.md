# ADR-020：學習網頁只用 notebooklm-py 的公開介面：Studio 列表與下載 cookie 由本專案自己實作（方案 C）

- **狀態**：Accepted <!-- Proposed | Accepted | Superseded by ADR-NNN -->
- **日期**：2026-12-01
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 背景與問題

學習網頁原本用 notebooklm-py 的私有方法 client.artifacts._list_raw 列 Studio、用 notebooklm.auth.load_httpx_cookies 讀登入 cookie；套件一升級（例如私有方法改名）學習網頁就壞。2026-12-01 審查評估五個方案：A 完全自寫（約 3–5 千行，Google 改介面時只能自己逆向修）、B 維持鎖版本、C 只自寫最脆弱的部分、D 把套件複製進專案、E 官方 API（目前只有企業版）。使用者 2026-12-01 選 C。

## 2. 評估過的方案

| 方案 | 優點 | 缺點 |
|---|---|---|
| A 完全自寫客戶端 | 不再依賴第三方 | 3–5 千行；Google 改介面時沒有社群幫忙修 |
| B 維持鎖版本 | 不用改 | 學習網頁仍依賴私有方法，升級容易壞 |
| **C 只自寫最脆弱的部分（採用）** | 改動小（約 130 行），把私有依賴收回 | 其餘操作仍依賴套件；Google 改格式仍要更新 |
| D 把套件複製進專案 | 可以自己修補 | 等於要自己同步上游 16 萬行 |
| E 官方 API | 最穩定 | 目前只有企業版（Google Cloud），個人帳號不能用（未查證） |

## 3. 決策與理由

notebooklm-py 仍是操作 Gemini Notebook 的主要工具（ADR-001 其餘不變）。學習網頁改為：(1) adapters/notebooklm/studio_listing.py 自己定義 Studio 列表請求（RPC id gArtLc、參數、拆封回應），透過公開的 client.raw.call 送出；(2) adapters/notebooklm/session_cookies.py 自己讀 storage_state.json 的 Google cookie（保留 domain/path，不記錄值）。tests/test_studio_listing.py 檢查 RPC id 仍與已安裝套件的 RPCMethod.LIST_ARTIFACTS 相同、學習網頁 adapter 不再出現 _list_raw 或 notebooklm.auth。實測（唯讀）：真實筆記本 87 列，新舊結果除了每次重新簽發的下載網址外完全相同；用新的 cookie 讀取器下載一份學習網頁 214 KB 成功。

## 4. 影響與代價

升級 notebooklm-py 時，學習網頁只受公開介面（client.raw.call、chat.ask、artifacts.rename）與 Google 端格式影響；RPC id 若改名，測試會先失敗。Google 改 Studio 列表格式時仍要更新 studio_listing.py 與 fixture。其餘 37 個操作仍依賴 notebooklm-py（之後如要再收回，照同樣模式逐個搬進 adapter）。

## 相關文件

- [ADR-012](012-note-studio-phase1-markdown-pipeline.md)
- [ADR-029](029-progressive-notebooklm-py-replacement.md)
- [SPEC-025](../specs/025-robustness-backlog.md)
- [SPEC-031](../specs/031-multi-role-optimization.md)
- [SPEC-046](../specs/046-studio-sites-comics-and-settings.md)
