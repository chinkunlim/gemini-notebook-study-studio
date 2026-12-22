# SPEC-046：Studio 原生 Sites、Comics 漫畫產出與 Audio 新版詳細設定

- **狀態**：Implemented
- **日期**：2026-12-20
- **相關任務 / ADR**：SPEC-006、SPEC-021、ADR-020

## 1. 目標

Gemini Notebook 的 Studio 面板已將 **Sites** 獨立為原生 Studio 功能，並新增 **Comics（漫畫）** 與 **Audio Overview（Immersive 模式）**。
本規格將：
1. 把 `learning_site` / `course_learning_site` 從「對話 `chat.ask` 觸發」改為直接呼叫 Studio `CREATE_ARTIFACT`（`R7cb6c`，類型 `10`）。
2. 新增 `comic` / `course_comic` 產出類型，支援其全部 Studio 細項設定、PDF 下載、命名歸檔、額度預檢與研讀工作室檢視。
3. 補齊新版 **Audio Overview** 的 `immersive` 格式與分鐘數設定（`5` / `10` / `20` / `30` / `40` 分鐘），同時保留既有設定值向下相容。

## 2. 使用情境

- 使用者在課程設定或單一產出設定中選擇漫畫風格（Default / Watercolor / Kawaii / Fantasy）、版面（Landscape / Portrait）、篇幅（One-page / Medium / Long）與自訂描述，排入佇列後自動產生並下載 `comic.pdf`（整門課為 `_course_synthesis/course_comic.pdf`），可在研讀工作室直接閱讀。
- 使用者排入「學習網頁」或「整本書學習網頁」時，系統直接透過 Studio Sites RPC 取得 `artifact_id` 並等待完成後下載 HTML，不再依賴對話問答猜測。
- 使用者在語音設定可選擇 `Immersive (BETA)` 與分鐘數，既有使用 `deep_dive` / `brief` / `critique` / `debate` 的課程完全不受影響。

## 3. 需求

- **必須 (Must)**：
  - **R1 Sites Studio RPC**：`LearningSiteHelper` 新增透過 `CREATE_ARTIFACT`（`R7cb6c`、類型 `10`）觸發網站生成的方法，帶入提示詞與語系代碼，直接回傳 `artifact_id` 並等待 Studio 狀態完成後下載 HTML；下載共用 Google 網域與登入 cookie 守衛。
  - **R2 Comics 產出類型與設定**：
    - `ArtifactType` 新增 `COMIC = "comic"` 與 `COURSE_COMIC = "course_comic"`（不加入既有預設 profile）。
    - `GenerationOptions` 新增 `comic_style`（`default` / `watercolor` / `kawaii` / `fantasy`）、`comic_format`（`landscape` / `portrait`）、`comic_length`（`one_page` / `medium` / `long`），`fields_for_type` 與網頁設定表單（`studio-settings.js`）完整支援課程層級與單一產出覆寫。
    - `ComicHelper` 透過 `CREATE_ARTIFACT`（`R7cb6c`、類型 `12`）觸發漫畫生成，輪詢 `gArtLc`（類型 `12`）直到完成，從 `row[38][3]` 下載 PDF 至 `comic.pdf` / `course_comic.pdf`（支援 `_vN` 版本化）。
    - 整合 `domain/naming.py`、`quota_planner.py`、`adopt_output_matchers.py`、`studio-queue.js` 與研讀工作室檢視入口。
  - **R3 Audio Overview 新版設定**：`audio_format` 新增 `immersive`（保留既有 4 種），新增 `audio_immersive_duration`（`5` / `10` / `20` / `30` / `40`）；選用 `immersive` 時送出對應 Studio RPC 格式代碼 `6` 與分鐘數。
  - **R4 向下相容與三層設定**：既有資料庫中沒有新欄位的課程 JSON 讀取後自動補上預設值（不需 DB migration）；新選項支援全域預設 ➔ 課程設定 ➔ 單一產出覆寫。
- **不做 (Out of scope)**：移除既有 `critique` / `debate` / `long` 語音選項（保留相容）；將 `comic` 加入預設 profile；自動從 `gArtLc` 同步未經本系統排程的漫畫。

## 4. 介面 / API

- 無新增 HTTP/MCP 端點；既有 `/api/courses/{code}/options`、`/api/courses/{code}/artifact-types`、`/api/jobs/{job_id}/options` 及對應 MCP 工具自動包含新產出類型與設定欄位。

## 5. 驗收標準

- [x] **S1** `Given` `GenerationOptions` 含預設或自訂 `comic_style` / `comic_format` / `comic_length` / `audio_format="immersive"` / `audio_immersive_duration`，`When` 透過 `merge_generation_options` 與 `fields_for_type` 驗證與查詢，`Then` 合法值通過、非法值拋出 `InvalidInputError`，且 `comic` / `course_comic` 回傳正確欄位清單。
- [x] **S2** `Given` 課程使用舊版僅含既有欄位的 `generation_options` JSON，`When` 載入課程設定，`Then` 自動補齊新欄位預設值且不影響既有值。
- [x] **S3** `Given` `LearningSiteHelper` 與 `ComicHelper`（搭配 fake `client.raw.call` 與 fake Google 下載回應），`When` 執行 Sites（type `10`）與 Comics（type `12`）生成與下載，`Then` 送出正確 `R7cb6c` payload、解析 `gArtLc` 狀態列與下載網址並原子寫入 `.html` / `.pdf`，非 Google 網域或登入頁正確拋錯。
- [x] **S4** `Given` `ArtifactRunner` 收到 `comic` / `course_comic` 或 `learning_site` / `course_learning_site` 工作，`When` 執行 `process`，`Then` 正確分派並產出版本化檔案。
- [x] **S5** 前端 `tsc -p jsconfig.json`、`js_global_check.py`、CSP 檢查與全部單元／整合測試通過。

## 6. 未決問題

- `Comics` 的 `row[36]` 視覺風格代碼（`Watercolor`、`Kawaii`、`Fantasy`）與 `Immersive` Audio 的 `R7cb6c` payload 細節，待實機驗證一次後微調對應代碼表。
