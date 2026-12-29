# ISSUE-122：筆記檢視頁把心智圖與流程圖顯示成文字，Gemini 拆行的表格也會壞掉

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-29
- **Agent**：`claude-code`
- **任務**：`TASK-002`
- **相關紀錄**：ISSUE-013、ISSUE-046（Markdown 先跳脫再渲染的安全做法，這次沿用）

## 1. 現象

使用者回報「我的 mindmap 是文字顯示」。在 `GET /api/notes/view/{course_key}?path=...`（研讀工作室「筆記生成」的檢視頁）開啟 NoteStudio 筆記：

- 模組一的 ```` ```mindmap ```` 區塊沒有畫成心智圖：頁面出現一行字面上的 ```` ```mindmap ````，根節點變成 `<h1>`，其餘變成項目符號清單。
- ```` ```mermaid ```` 流程圖變成一長串原始碼文字（`Start -->|...| D1 D1 -->...`）。
- 筆記開頭的 front matter（`chapter: 02 title: ...`）被當成內文顯示。
- 舊版匯入的筆記把整個模組包在 ```` ```markdown ```` 裡，裡面又有 ```` ```text ````（ASCII 樹狀心智圖）與 ```` ```flowchart ````，開關配錯，整頁亂掉。
- 部分矩陣表格（模組五）在儲存格裡換行、空行，一列被拆成多行，表格在第一個壞掉的列就中斷，其餘變成帶 `|` 的段落。

- **錯誤訊息**：無（純顯示問題）
- **重現步驟**：在 DATA_DIR 的 252 份 NoteStudio 筆記用 `report_to_html` 渲染：96 份可見字面 ```` ``` ````、4 份有 `<p>| ... |` 的表格殘骸（2026-12-29 掃描）。
- **影響範圍**：筆記檢視頁、NotebookLM 報告 HTML（`artifact_runner`）、AI 家教與問答的回答片段（`markdown_fragment`）。NotebookLM 產生的心智圖（`mindmap.opml/json`）不受影響，它走另一條路（`mindmap_to_html`），實測正常。

## 2. 根本原因

1. `services/converters/report_converter.py::markdown_fragment` 只開 `tables`、`sane_lists`，沒有 fenced code 支援，```` ``` ```` 對 Python-Markdown 只是一般文字；而且原文先整份跳脫 `<`、`&`，就算開了 fenced code 也會雙重跳脫。
2. 提示詞（`assets/prompts/modular_specs/01_mindmap_spec.md`）要求 markmap 相容的 ```` ```mindmap ```` 區塊，但 App 裡沒有任何程式把它畫成圖；舊版提示詞輸出的 ASCII 樹（```` ```text ````）同樣沒有。
3. 沒有處理 Gemini 輸出的常見變形：結束 fence 後面接頁碼（```` ```(p. 1, 3) ````）、整個模組包在 ```` ```markdown ```` 裡且內有巢狀 fence、表格儲存格內換行。

## 3. 修正或規避方式

- 新增 `services/converters/fenced_blocks.py`：在跳脫與 Markdown 渲染**之前**，用堆疊配對 fence（有語言的 fence 一律開新區塊、空白 fence 關最內層），把區塊換成佔位符，渲染後放回；內容只跳脫一次。
  - ```` ```mindmap ````（markmap 條列）與 ```` ```text ```` ASCII 樹 → `outline_to_tree`／`ascii_tree_to_tree` 轉成 `{title, children}`，整頁用 iframe `srcdoc` 嵌入既有的離線互動心智圖（`mindmap_to_html`，加 `standalone` 讓它保留自己的工具列），下方附可展開的大綱文字；AI 回答片段只顯示巢狀清單。
  - ```` ```mermaid／flowchart／graph ```` → 保留換行的標示程式碼區塊（App 沒有內建 Mermaid 函式庫）。
  - ```` ```markdown ```` 外框 → 拆掉外框，內容照一般筆記渲染。
  - 結束 fence 後的頁碼保留在區塊後面。
- 新增 `services/converters/table_repair.py`：表頭與 `---` 之後，依表頭的 `|` 數把被拆開的列接回一行，儲存格內換行改成 `<br>`；沒有空行隔開的下一個 `|` 行視為新列（合法 Markdown 可省略結尾 `|`）。
- `report_to_html` 移除開頭的 front matter。
- 程式碼註解：`Refs: ISSUE-122`。

修正後同樣 252 份筆記：表格殘骸 0 份；可見字面 ```` ``` ```` 只剩 6 份「排版標記與語法規範手冊」（內文用行內程式碼介紹語法，屬正常）與 1 份 Gemini 把 fence 黏在標題後的輸出錯誤；心智圖 55 個（markmap 37、ASCII 樹 18）、Mermaid 區塊 107 個。瀏覽器實測（隔離伺服器 8772，複製 3 份真實筆記）：心智圖可縮放、工具列可用、主控台無錯誤；拆行表格 4 個表都完整。

Mermaid 是否要畫成圖（需要內建約 3 MB 的 mermaid.js 或自寫渲染）未做，留給使用者決定（ROADMAP R-11 已有 Mermaid 檢查項目）。

## 4. 防回歸

- `tests/test_report_fenced_blocks.py::FencedBlockRenderTest`（字面 fence、front matter、互動心智圖、Mermaid 區塊、只跳脫一次、表格、AI 片段用清單）
- `tests/test_report_fenced_blocks.py::GeminiOutputQuirksTest`（fence 後接頁碼、拆行表格、不合併省略結尾 `|` 的列、```` ```markdown ```` 巢狀外框）
- `tests/test_report_fenced_blocks.py::AsciiTreeTest`
- `tests/test_report_fenced_blocks.py::OutlineToTreeTest`
