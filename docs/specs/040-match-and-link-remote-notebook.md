# SPEC-040：連結前先列出相近遠端筆記本供使用者選擇

- **狀態**：Implemented <!-- Draft | Approved | Implemented | Deprecated -->
- **日期**：2026-12-13
- **相關任務 / ADR**：SPEC-024, SPEC-039, 核心規則 13（三入口一致）

## 1. 目標

在為課程建立新的 Gemini Notebook 之前，先列出帳號中現有的遠端筆記本並依課程課號／名稱相似度排序，讓使用者確認是否要連結既有筆記本（並可選擇順便同步遠端既有產出），確認沒有後才新建筆記本，避免重複建本與浪費額度。

## 2. 使用情境

- **剛建立課程、尚未連結筆記本**：在課程詳情頁點選「搜尋並連結既有筆記本」，系統列出遠端筆記本並將名稱／課號最相近的排在最前面；使用者可點「連結這本」（可勾選「同時同步遠端產出」），或確認沒有相近者。
- **加入課程精靈 Step 4**：預覽課程時可選擇是否連結既有的遠端筆記本，或維持「未指定（執行時自動比對／新建）」。
- **AI 工具（MCP / OpenAPI）**：支援查詢相近筆記本與帶 `confirm=True` 的連結操作。

## 3. 需求

- **必須 (Must)**：
  - **R1 相似度排序**：`rank_similar_notebooks(notebooks, course)` 依精確標題、課號／課程代碼比對、名稱子字串與詞彙重疊排序，標示 `score` 與 `matched`。
  - **R2 連結與可選同步**：`link_course_notebook(course_code, notebook_id, sync_artifacts=False)` 儲存 `notebook_id`、嘗試對齊遠端來源狀態，並在 `sync_artifacts=True` 時執行遠端產出同步。
  - **R3 三入口一致**：同時提供 HTTP 路由（`GET /api/courses/{code}/remote-notebooks`、`POST /api/courses/{code}/link-notebook`）、MCP 工具（`find_similar_notebooks`、`link_course_notebook` 含 `confirm` 參數）與 Web UI 操作介面。
  - **R4 連結後自動正規化更名**：連結既有筆記本後，自動將遠端 Gemini Notebook 重新命名為標準課程標題（如 `[115-1_CP31000] 生涯諮商與實務`），避免日後需要重複查找。

## 4. 驗收場景（Scenarios）

- **S1（相近筆記本排序）**：
  - **Given** 遠端有數本筆記本，其中一本標題含課程課號或部分課名（無學期前綴）
  - **When** 呼叫 `find_similar_notebooks` 或 `GET /api/courses/{code}/remote-notebooks`
  - **Then** 最相近的筆記本排在第一位且 `matched` 為 `True`。
- **S2（連結筆記本與可選同步）**：
  - **Given** 一門尚未設定 `notebook_id` 的課程與遠端既有筆記本
  - **When** 呼叫 `POST /api/courses/{code}/link-notebook`（`sync_artifacts=True`）
  - **Then** 課程的 `notebook_id` 更新為目標 ID、遠端筆記本自動更名為標準課程標題、回傳同步結果；MCP 工具未傳 `confirm=True` 時拒絕執行。
- **S3（前端介面與型別檢查）**：
  - **Given** 課程詳情頁顯示未連結筆記本狀態
  - **When** 點擊「搜尋並連結既有筆記本」並選取目標
  - **Then** 嚴格 CSP 與 `tsc` 型別檢查均無錯誤。
