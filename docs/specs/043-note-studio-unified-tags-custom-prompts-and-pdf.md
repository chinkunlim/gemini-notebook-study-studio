# SPEC-043 — 筆記生成（Note Studio）統一標記、模型與 Notebook 直選、自訂提示詞及確定性 PDF 匯出

- **狀態**: `Implemented`
- **日期**: `2026-12-14`
- **來源**: 使用者設計討論確認（全部一步到位）

## 1. 目標
一次完成「筆記生成（Note Studio Phase 1）」的提示詞統一規範、介面簡化與操作升級，並提供確定性出版級 PDF 匯出：
1. **統一提示詞標記與防截斷**：結束標記改用純文字 `===END===`（驗證器同時相容 `===END===`、`[END_OF_NOTE]`、`<!-- END -->`），全 8 份提示詞統一「標題不計層級、正文 2 空白縮排 `- ` 最多 5 層、公式一律 LaTeX 且分數用 `\\dfrac` 不縮字」規範。
2. **精簡設定 ＋ 模型下拉選單 ＋ 直接選 Notebook**：主畫面僅留選課程／既有 Notebook、選講次、生成後端、模型下拉選單（預設 `Hydrogen`）；手動代碼／PDF 路徑／UUID 收進折疊的「進階設定」；選課程或選既有 Notebook 時自動帶入 `notebook_id` 與 `source_ids`（免重傳）。
3. **使用者自訂提示詞版本**：支援在介面直接修改提示詞、另存為個人自訂版本（存於 `DATA_DIR/prompts/custom/<step_id>_spec.md`，不覆蓋原廠 `assets/prompts/modular_specs/*.md`），並在生成時自動優先採用自訂版本或一鍵還原原廠預設。
4. **確定性單章 PDF 匯出**：支援從「筆記生成」頁將縫合後的 `.md` 直接匯出為 `.pdf`（存於 `03 Notes/NoteStudio/` 旁），樣式鎖定：懸掛縮排（第二行對齊 bullet 後第一個字）、正文 `text-align: justify`、LaTeX 公式與分數分子分母等大字體。

## 2. 驗收場景（Given / When / Then）

### S1：統一結束標記與 5 層縮排驗證
- **Given** 模型回傳含 `===END===`（或 `[END_OF_NOTE]`／`<!-- END -->`）的模組筆記
- **When** `validate_step_output` 驗證該步驟輸出
- **Then** 驗證通過並自動剝除結束標記；若縮排超過 5 層（> 8 個前導空白的條列）則發出結構警告／錯誤，且所有 8 份 `modular_specs/*.md` 皆反映統一格式規範

### S2：使用者自訂提示詞多版本與新增自訂步驟（`09+`）
- **Given** 使用者在 UI／HTTP／MCP 編輯某步驟並以版本名稱儲存（例如 `考前速成版`），或新增額外自訂步驟（例如 `09_clinical_case`）
- **When** 儲存、切換啟用版本、刪除版本或執行生成
- **Then** 命名版本獨立存於 `DATA_DIR/prompts/custom/versions/<step_id>/<version>.md` 並記錄於 `active.json`，新增步驟記錄於 `custom_steps.json`；切換版本後預覽與生成立即採用該版本，且原廠 `assets/prompts/modular_specs/` 維持不變

### S3：確定性 PDF 匯出（懸掛縮排 + Justified + `\dfrac` 等大分子分母）
- **Given** 一份已生成的單章 `.md` 筆記（含多層 `- ` 清單、`:::QEC`／`:::康乃爾`／`:::題目` 區塊與 LaTeX 分數）
- **When** 呼叫匯出 PDF（HTTP `POST /api/notes/export-pdf`、MCP 或 UI「匯出 PDF」按鈕）
- **Then** 透過本機渲染產生 `.pdf`（寫入 `03 Notes/NoteStudio/`），HTML/CSS 明確包含 `text-align: justify`、清單懸掛縮排（`padding-left` + `outside` 或固定符號欄對齊文字首字）與 `\frac` → `\dfrac` 等大字體樣式

### S4：Notebook 直選與精簡介面（HTTP / MCP / UI 三入口一致）
- **Given** 使用者開啟「筆記生成」頁
- **When** 選擇模型下拉選單、選擇既有 Gemini Notebook 或已註冊課程、或展開進階設定
- **Then** UI 無 console／CSP 錯誤，`#ngModel` 為 `<select>`（含 `Hydrogen`），選取 Notebook 會自動填入 `notebook_id` 且切至 `notebooklm` 後端不需重傳 PDF
