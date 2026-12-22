# ISSUE-105：set_artifact_selection 只為新增類型建工作，導致既有勾選類型的新章節漏排

- **狀態**：Fixed
- **日期**：2026-12-21
- **Agent**：`antigravity`
- **相關**：`services/course_settings.py`、`adapters/db/queue_repository.py`

## 1. 症狀

課程先前已勾選 `mind_map`（或 `audio`、`infographic`、`flashcards` 等），後來新增章節或重新按下「儲存並排入佇列」時，只會為「新勾選的類型（`added = new - old`）」建立工作，已經在 `selected_chapter_artifacts` 裡的類型完全不會補建缺漏章節的工作。

## 2. 根因

`CourseSettingsService.set_artifact_selection` 只過濾 `if j.artifact_type.value in added` 才呼叫 `enqueue_jobs`。

## 3. 解法與防線

1. `QueueRepository.enqueue_jobs` 本身已對 `(course_code, lecture_no, artifact_type, version)` 做去重，不會重複建立已有紀錄的工作。
2. 將 `set_artifact_selection` 改為在 `enqueue_jobs` 前先呼叫 `AdoptOutputsService.adopt_existing_outputs(code, dry_run=False)` 將硬碟既有產出納管為 `done`，再針對所有勾選中的類型（`if j.artifact_type.value in new`）補齊缺漏的 `(講次, 產出類型)`，避免重複生成已存在的檔案。
3. 於 `tests/test_job_settings.py` 新增 `test_set_artifact_selection_queues_missing_slots_for_existing_types` 與 `test_set_artifact_selection_adopts_existing_files_instead_of_queueing` 鎖定。
