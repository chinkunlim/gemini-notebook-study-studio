# ADR-029：漸進式汰換 notebooklm-py 與 Studio 新功能自建 RPC

- **狀態**：Accepted
- **日期**：2026-12-20
- **Agent**：`antigravity`
- **任務**：`SPEC-046`

## 1. 背景與問題

Gemini Notebook（`notebook.google.com`）持續快速改版 Studio 功能：
1. 新增了 `Sites`（Studio 原生類型 `10`）、`Comics`（類型 `12`）、`Audio Immersive (BETA)`（格式 `6` 與分鐘數）、以及 `Quiz` 題型 / 含圖片選項等；`notebooklm-py`（鎖定 `0.8.6`、PyPI 最新 `0.8.7`）尚未支援或跟進不及。
2. `Data Table`、`Audio Critique / Debate / Long`、`Video Brief` 等舊選項已從 Gemini Notebook 網頁端下架或隱藏，但仍存在於 `notebooklm-py`。
3. 長期而言，專案不應將所有核心能力綁死在第三方非官方套件上，以防其停更或與網頁端脫節時無法快速應變。

## 2. 評估過的方案

| 方案 | 優點 | 缺點 |
|---|---|---|
| **A：立刻全面重寫移除 `notebooklm-py`** | 完全擺脫第三方依賴 | 需重寫 `batchexecute` 編解碼、token 萃取、檔案上傳與 20+ 個 RPC 與下載器，短期工程量大、風險高 |
| **B：被動等待 `notebooklm-py` 升級** | 不用自己寫 RPC | 無法即時支援 Sites / Comics / Immersive Audio 等新功能，且可能被上游破壞性改版卡住 |
| **C：漸進式汰換（本決策）** | 上層已透過 Protocol 完全隔離；新功能與缺口直接在 `adapters/notebooklm/` 自建 RPC 與下載器，既有穩定功能暫留 `notebooklm-py`，未來可逐一平滑抽換底層 transport | 短期內 `adapters/notebooklm/` 同時並存 `notebooklm-py` 與自建 `client.raw.call` |

## 3. 決策與理由

採行 **方案 C（漸進式汰換 `notebooklm-py`）**：
1. 嚴格維持「只有 `adapters/notebooklm/` 依賴 `notebooklm-py`」，`domain/`、`services/`、`entrypoints/` 只透過 Protocol 互動（延續 ADR-001 / ADR-005 / ADR-020）。
2. 所有 `notebooklm-py` 尚未支援的 Studio 新功能（如 `Sites`、`Comics`、新版參數）一律在 `adapters/notebooklm/` 以 `create_studio_artifact`（`R7cb6c`）、`list_studio_rows`（`gArtLc`）與 `google_download.py` 自建實作。
3. `notebooklm-py` 內仍有但 Gemini Notebook 網頁端已停用/下架的功能（如 `data_table`、`audio_format` 的 `critique`/`debate`、`audio_length` 的 `long`、`video_format` 的 `brief`），在 UI 與設定中明確標記「已停用／舊版已下架」，同時保留 domain 枚舉與舊紀錄檢視的向下相容性。
4. 未來若 `notebooklm-py` 停更或需要完全移除，僅需在 `adapters/notebooklm/` 實作自建 `RawRpcClient`（cookie、CSRF token 與 `batchexecute`）並逐項替換即可，上層零修改。

## 4. 影響與代價

- **正面影響**：新功能可隨 Gemini Notebook 改版即時補齊，不被第三方套件發布節奏限制；舊課程資料與測試維持 100% 向下相容。
- **代價**：需自行維護自建 RPC 的參數格式測試與 fixture（如 `tests/test_studio_sites_comics.py`、`tests/test_studio_listing.py`），當 Google 改變 `R7cb6c` / `gArtLc` 結構時需更新 fixture 與對照表。
