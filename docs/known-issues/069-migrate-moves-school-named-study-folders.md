# ISSUE-069：遷移學習資料夾會把已在 study/ 的校方命名課程搬到純課名資料夾

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-11-25
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

在真實資料上預覽 POST /api/courses/migrate-study-layout（dry_run=true）時，115-1_CP90210 與 115-1_GC90310 顯示 planned，目標為 study/115-1/研究方法概論 與 study/115-1/和 AI 一起寫程式；若實際執行（網頁 API 或 MCP migrate_study_layout confirm=True），會把課程搬離校方命名的 CP__90210-… / GC__90310-… 資料夾。115-1_CP91000 只因 subject 剛好等於資料夾名稱而未受影響。

- **錯誤訊息**：沒有錯誤；dry-run 回傳 `115-1_CP90210 planned → study/115-1/研究方法概論`、`115-1_GC90310 planned → study/115-1/和 AI 一起寫程式`。
- **重現步驟**：
  1. 以 record-only 登錄或整併一門位於 `study/115-1/CP__90210-研究方法概論/` 的課程（`subject=研究方法概論`）。
  2. 呼叫 `POST /api/courses/migrate-study-layout`，body `{"dry_run": true}`。
  3. 該課程顯示 `planned`，目標為不含課號前綴的資料夾。
- **影響範圍**：`services/study_migration.py::_migrate_one_course`（HTTP `migrate_study_layout`、MCP `migrate_study_layout`）與 `services/legacy_consolidation_ops.py::apply_folder_rename_step`。真實資料未被搬動（只執行過 dry-run）。

## 2. 根本原因

study_migration._migrate_one_course 一律用 resolve_course_study_dir(term, subject) 重新計算目標路徑，只有計算結果剛好等於現有 study_dir 才略過；而 record-only 登錄把 subject 設為課名、legacy_consolidation_ops.apply_folder_rename_step 卻把 subject 設為完整資料夾名稱，兩者不一致，導致已在 study/ 底下的課程被判定為需要搬移。

## 3. 修正或規避方式

study_migration 新增 _is_inside_study_root：課程 study_dir 已是 study_root_dir 底下的既有資料夾時直接回傳 already_migrated，不搬移、不改 DB；apply_folder_rename_step 改以 parse_course_folder 解析出的課名（例如 生物統計學）寫入 subject。真實資料預覽三門課皆為 already_migrated。（相關程式碼註解加 `Refs: ISSUE-069`）

## 4. 防回歸

`services/study_migration.py` 已隨 study 遷移功能退役（`test_migrate_study_layout_retired.py` 確認入口已移除）；整併流程的課程名稱由下列第一個測試斷言。

- `tests/test_legacy_consolidation.py::LegacyConsolidationTests::test_apply_consolidates_folder_rename_singular_merge_notes_assign_and_inventory`
- `tests/test_migrate_study_layout_retired.py::MigrateStudyLayoutRetiredTest`

## 相關文件

- [ADR-018](../adr/018-retire-migrate-study-layout.md)
- [SPEC-019](../specs/019-web-gap-fill-profile-resume-retention.md)
- [SPEC-023](../specs/023-retire-migrate-study-layout.md)
