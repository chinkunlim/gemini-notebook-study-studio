# 功能盤點（FEATURE_INVENTORY）

> 由 `scripts/feature_inventory.py` 從程式產生，請勿手改；新增或移除功能後重新產生（SPEC-032 R27）。

## 數量

| 入口 | 數量 |
|---|---|
| MCP 工具（完整） | 149 |
| MCP 工具（`--toolset study`） | 24 |
| HTTP 操作 | 188 |
| 網頁頁面 | 7 |
| 研讀工作台項目 | 13 |
| 網頁動作（data-on-*） | 220 |

## 使用量從哪裡來

- 網頁：`studio-usage.js` 記錄頁面（`view:<id>`）、工作台項目（`tool:<id>`）與每個 data-on-* 動作的次數，
  分批送到 `POST /api/usage`，存在本機資料庫 `feature_usage` 表；`GET /api/usage` 讀取。
- MCP／HTTP：log（`DATA_DIR/logs/`）有每次呼叫的開始與結束；沒有另外計數。

## 去留規則

功能數量只增不減會讓介面與 AI 工具越來越難選。每次發版前看一次本表與使用統計（設定 →「使用統計」，
或 `GET /api/usage`；只存在這台電腦的資料庫，名稱與次數，不含內容）：

| 情況 | 判斷 | 做法 |
|---|---|---|
| 頁面動作或工作台項目 90 天內 0 次使用，且沒有 MCP／HTTP 使用者 | 移除候選 | 寫進 CHANGELOG「Deprecated」，下一版移除；先問使用者 |
| 兩個功能做同一件事（例如兩個入口開同一個面板） | 合併 | 留使用次數多的入口，另一個改成捷徑或移除 |
| MCP 工具只有完整工具組用到、`study` 工具組沒有 | 保留 | AI 用戶端改用 `--toolset study` 時不受影響 |
| 會修改或刪除資料的 MCP 工具 | 保留但要 `confirm` | 核心規則 13 |
| 新功能 | 三個入口一起接 | HTTP、MCP、網頁（核心規則 13），本表重新產生 |

每次發版在 CHANGELOG 寫「功能數量：MCP n、HTTP n、頁面 n、工作台 n、頁面動作 n」與上一版的差。

## 網頁頁面

| id | 名稱 |
|---|---|
| `overview` | 研讀總覽 |
| `studio` | 研讀工作室 |
| `review` | 弱點複習 |
| `literature` | 文獻收集 |
| `notesgen` | 筆記生成 |
| `queue` | 批次排程 |
| `record` | 學習紀錄 |

## 研讀工作台項目

| id | 名稱 |
|---|---|
| `notes` | 講義 |
| `video` | 影片摘要 |
| `site` | 學習網頁 |
| `report` | 報告 |
| `notestudio` | NoteStudio 筆記 |
| `mindmap` | 心智圖 |
| `infographic` | 資訊圖表 |
| `slides` | 簡報 |
| `table` | 資料表 |
| `quiz` | 測驗 |
| `flash` | 學習卡 |
| `tutor` | AI 家教 |
| `qa_notes` | 問答筆記 |

## MCP 工具

| 工具 | study | 說明 |
|---|---|---|
| `add_courses` |  | Register course folders and enqueue generation jobs (requires confirm=True). |
| `add_literature` |  | Add APA, DOI, or title entries to the literature fetch queue (requires `confirm=True`). |
| `add_text_source` |  | Add pasted plain text as a source in a course notebook. |
| `add_url_source` |  | Add a web or YouTube URL source to a course notebook. |
| `adopt_existing_outputs` |  | Preview (`dry_run=True`) or adopt existing local NotebookLM files into `done` jobs. |
| `ask_notebook_question` |  | Ask a question grounded in a course's Gemini Notebook (all or one lecture). |
| `ask_tutor` | ✓ | Ask the Socratic tutor (requires confirm=True; calls Gemini Notebook and saves the chat). |
| `check_database` |  | Run the SQLite integrity check and make a backup into DATA_DIR/backups/ now. |
| `configure_notebook_chat` |  | Configure Gemini Notebook chat goal and response length. |
| `copy_course_options` |  | Copy one course's generation options, language, and mock exam count to other courses. |
| `delete_course` |  | Remove a course from this app; outputs move to DATA_DIR/deleted/, Gemini Notebook untouched. |
| `delete_course_source` |  | Delete a source from a course's Gemini Notebook (requires confirm=True). |
| `delete_font` |  | Delete a downloaded font (requires confirm=True). |
| `delete_literature` |  | Delete a literature item from the tracker list (requires `confirm=True`). |
| `delete_remote_artifact` |  | Delete a remote Gemini Notebook artifact (requires confirm=True). |
| `download_course_files_locally` |  | Download all remote sources and artifacts of a linked course to DATA_DIR (requires confirm=True). |
| `explain_question` | ✓ | Ask Gemini Notebook why an answer is correct, from the course's sources (requires confirm=True). |
| `export_all_data` |  | Export all study data (database and study files) into DATA_DIR/exports. Sign-in data is never |
| `export_learning_data` |  | Write quizzes, mistakes, reviews and finished steps as a CSV zip into scratch/outputs/. |
| `export_learning_record` |  | Export cross-term learning record to Markdown (`md`) or a PDF file (`pdf`). |
| `export_literature_apa` |  | Export sorted APA 7 reference list for a course or all tracked items. |
| `export_remote_artifact` |  | Export a report or data table to Google Docs or Sheets. |
| `file_item` |  | Move a file into `<course_code>:<role>[/<subfolder>]` (requires confirm=True). |
| `find_similar_notebooks` |  | List remote Gemini Notebooks ranked by similarity to a course. |
| `generate_cinematic_video` |  | Generate a cinematic video overview in Gemini Notebook. |
| `generate_from_sources` |  | Generate a Studio artifact or custom report for selected source IDs. |
| `generate_key_points` |  | Ask Gemini Notebook for a lecture's key points (requires confirm=True; uses chat quota once). |
| `generate_literature_review` |  | Generate a Literature Review for one paper via Gemini Notebook (requires `confirm=True`). |
| `get_artifact_files` | ✓ | List generated deliverable files present on disk for a course. |
| `get_course_artifact_types` |  | Read which artifact types a course generates (read-only). |
| `get_course_options` |  | Read a course's Gemini Notebook generation options and allowed values (read-only). |
| `get_course_status` | ✓ | Get lecture breakdown and artifact generation state for a course. |
| `get_cram_pack` | ✓ | Build a prioritized cramming pack for selected lectures and time budget (read-only). |
| `get_due_reviews` | ✓ | Flashcards and mistakes due for review now (read-only). |
| `get_feature_usage` |  | Local page usage counts and the features unused for 30 days. |
| `get_focus_summary` | ✓ | Focus minutes and rounds finished on the ESP32 Companion today and over the last 7 days. |
| `get_insights` | ✓ | Lectures studied per week (last 4 weeks), second-attempt quiz gain and study streak. |
| `get_job_options` |  | Read one output's own settings and the settings it will actually use (read-only). |
| `get_job_prompt` |  | Show the prompt a job sends to Gemini Notebook (read-only). |
| `get_key_points` | ✓ | Saved key points of a lecture: verbatim quote, page, importance, note (read-only). |
| `get_learning_record` | ✓ | Build cross-term learning record summary. |
| `get_memory_strength` | ✓ | Forgetting-curve memory strength per lecture, study streak and heatmap (read-only). |
| `get_naming_guide` |  | Explain how artifacts are named on Gemini Notebook and locally (read-only). |
| `get_notebooklm_quota` | ✓ | Read the live Gemini Notebook usage meter and account limits (read-only). |
| `get_quiz` | ✓ | Retrieve generated quiz questions for a lecture. |
| `get_saved_explanations` | ✓ | Saved Gemini Notebook explanations of quiz questions (read-only, no quota). |
| `get_sign_in_status` |  | Report readiness across NotebookLM, Gemini Web, and library profiles without tokens. |
| `get_study_history` | ✓ | Retrieve student quiz attempt history for a course or specific lecture. |
| `get_study_layout` |  | Return configured study folder category names, aliases, and roles. |
| `get_study_plan` | ✓ | Today's plan: next step, per-lecture progress, exam countdown, reviews due (read-only). |
| `get_ui_preferences` |  | Read every remembered web preference (palette, layout, avatar, fonts…; read-only). |
| `get_usage_guide` |  | Explain how to use the studio and an effective study routine (read-only). |
| `get_weaknesses` | ✓ | Retrieve student mistake questions from the weakness notebook. |
| `import_all_data` |  | Import an export into this new installation (only when it has no courses yet). |
| `import_literature_to_course` |  | Import a downloaded literature PDF into its linked course folder (requires `confirm=True`). |
| `import_remote_notebook` |  | Reverse-import an existing Gemini Notebook as a local course (requires confirm=True). |
| `import_research_sources` |  | Import selected research sources into a course notebook. |
| `install_google_font` |  | Download a free Google Fonts family, e.g. "LXGW WenKai TC" (requires confirm=True). |
| `link_course_notebook` |  | Link an existing remote Gemini Notebook to a course (requires confirm=True). |
| `list_backups` |  | List database backups in `DATA_DIR/backups/`, newest first. |
| `list_course_notes` | ✓ | List saved Q&A Markdown notes for a course, optionally filtered by tag. |
| `list_course_sources` |  | List all remote Gemini Notebook sources and local lecture sync state for a course (read-only). |
| `list_courses` | ✓ | List all registered courses, progress completion, and Gemini Notebook links. |
| `list_data_exports` |  | List export files that can be imported (DATA_DIR/exports, ~/Downloads, ~/Desktop). |
| `list_expired_deleted` |  | Entries of DATA_DIR/deleted/ older than 90 days, with sizes. |
| `list_folders` |  | List sub-folders and their PDF counts, to find course folders (read-only). |
| `list_fonts` |  | List the Google Fonts downloaded for the web page (read-only). |
| `list_lecture_file_issues` |  | List lecture PDFs that are missing (deleted/renamed) or changed (Gemini Notebook has the old one). |
| `list_literature` |  | List tracked academic references and their download/import status. |
| `list_new_course_folders` |  | List course folders created or pasted under study/<term>/ (current term or later) not yet added. |
| `list_obsidian_sync_candidates` |  | List final `.md` notes under `03 Notes/` eligible for manual Obsidian sync. |
| `list_pending_textbooks` |  | List unsplit textbooks in active courses' 01 Materials folders with chapter counts. |
| `list_remote_artifacts` |  | List remote Gemini Notebook artifacts and mark active local versions. |
| `list_remote_devices` |  | List phones and tablets that signed in with the remote token. |
| `list_remote_notebooks` |  | List all remote Gemini Notebooks and show which ones are linked locally. |
| `list_textbooks` |  | List top-level textbook PDFs in a course's 01 Materials folders. |
| `list_unfiled` |  | List unfiled items waiting in `DATA_DIR/scratch/`. |
| `mark_study_step` | ✓ | Mark 'audio' or 'guide' done or undone for a lecture (requires confirm=True). |
| `notebooklm_login` |  | Open real Chrome so the user signs in to Gemini Notebook personally (requires confirm=True). |
| `notes_activate_prompt_version` |  | Switch the active prompt version for `step_id` (requires confirm=True). |
| `notes_create_custom_step` |  | Create a new custom prompt step (`09+`) using the standard skeleton (requires confirm=True). |
| `notes_export_pdf` |  | Export a stitched chapter `.md` note to a deterministic `.pdf` file (requires confirm=True). |
| `notes_gemini_auth_status` |  | Check whether the `gemini_web` note generation profile is logged in. |
| `notes_gemini_login` |  | Open a real Chrome window for interactive Google/Gemini sign-in (requires confirm=True). |
| `notes_gemini_logout` |  | Clear saved Gemini Chrome profile and session cookies (requires confirm=True). |
| `notes_generate_chapter` |  | Generate or rerun modular `.md` notes for one chapter (requires confirm=True). |
| `notes_get_status` |  | Get Phase 1 note generation status and pause state for a course. |
| `notes_import_legacy` |  | Import standalone `note-studio` `.md` notes into `03 Notes/NoteStudio` (requires confirm=True). |
| `notes_list_chapters` |  | List stitched chapter `.md` notes stored in `03 Notes/NoteStudio` or `scratch/notes`. |
| `notes_list_files` |  | List overview, PDF and module-draft note files, not only stitched chapters. |
| `notes_list_prompts` |  | List standalone modular `.md` prompt templates and their file paths. |
| `notes_pause_course` |  | Request a clean pause for a course's note generation (requires confirm=True). |
| `notes_preview_prompt` |  | Preview a modular `.md` prompt with chapter metadata filled in. |
| `notes_push_to_source` |  | Render a chapter `.md` note to PDF and upload to Gemini Notebook (requires confirm=True). |
| `notes_read_chapter` |  | Read the stitched Markdown note for a chapter. |
| `notes_read_file` |  | Read one note file by its relative path (Markdown content; PDFs return their path). |
| `notes_reset_custom_prompt` |  | Delete a user custom prompt override so the step reverts to default (requires confirm=True). |
| `notes_save_custom_prompt` |  | Save a named user-customized prompt version under DATA_DIR (requires confirm=True). |
| `notes_schedule_add` |  | Approve chapters for background Gemini note generation (runs while the web server is up). |
| `notes_schedule_pause` |  | Pause the note schedule after the current module. |
| `notes_schedule_resume` |  | Resume the note schedule. |
| `notes_schedule_status` |  | Show scheduled Gemini chapters, pause state, and the next quota resume time. |
| `notes_set_gemini_retention` |  | Configure how many days local Gemini cookies are kept (requires confirm=True). |
| `pause_queue` | ✓ | Pause worker task execution (requires confirm=True). |
| `preview_add_courses` |  | Preview lecture extraction and workload estimation for course folders. |
| `preview_data_import` |  | Describe an export (from list_data_exports) and whether this installation can receive it. |
| `process_literature` |  | Start a background job to identify and download pending literature PDFs (requires `confirm=True`). |
| `prune_backups` |  | Keep the newest `keep` backups and move older ones into `DATA_DIR/deleted/backups/`. |
| `purge_expired_deleted` |  | Permanently delete chosen expired entries of deleted/ (cannot be undone). |
| `push_note_to_source` |  | Upload a saved Q&A note as a source PDF to Gemini Notebook (requires confirm=True). |
| `query_literature_notebook` |  | Query the Gemini Literature Notebook to find relevant papers and insights. |
| `record_focus_session` |  | Store one finished focus round (source esp32). Needs confirm=True. |
| `refine_prompts_with_ollama` |  | Refine pending job prompts for a course using Ollama (requires confirm=True). |
| `refresh_literature` |  | Try to upgrade an author-copy PDF to the publisher's version of record (requires `confirm=True`). |
| `regenerate_artifact` |  | Enqueue a new version (v2, v3, ...) of one artifact; older versions are kept (requires confirm). |
| `register_past_courses` |  | Register scanned study-library course codes in record-only mode (requires confirm=True). |
| `register_study_folder` |  | Register a non-standard folder under `study/<term>/` with an explicit course number. |
| `relocate_handouts_to_textbook` |  | Preview or move chapter PDFs from 02 Handouts into 01 Materials/<book_folder>/ (numbers kept). |
| `rename_course_code` |  | Preview (`dry_run=True`) or apply transactional course-code rename (requires confirm=True). |
| `research_course_sources` |  | Run web discovery research in a course notebook. |
| `reset_ui_preferences` |  | Reset every web preference to the default except the listed keys (requires confirm=True). |
| `resolve_weakness_mistake` | ✓ | Mark a weakness mistake question as resolved/mastered (requires confirm=True). |
| `retry_course_failed_jobs` |  | Re-queue all failed (and optionally needs_review) jobs for a course (requires confirm=True). |
| `retry_item` |  | Reset a failed task back to pending (requires confirm=True). |
| `retry_remote_artifact` |  | Retry a failed remote artifact directly on Gemini Notebook. |
| `revise_remote_slide` |  | Revise a single slide in an existing slide deck artifact. |
| `revoke_remote_device` |  | Revoke one device so it must sign in with the token again. |
| `save_qa_note` | ✓ | Save a Q&A answer as a structured Markdown note with hierarchical tags (requires confirm=True). |
| `scan_study_library` |  | Scan `DATA_DIR/study/` by academic term for course candidates and non-course entries. |
| `set_course_archived` |  | Archive or restore a course without touching local study files (requires confirm=True). |
| `set_course_artifact_types` |  | Change which artifact types a course generates (requires confirm=True). |
| `set_course_display_name` |  | Change only a course's display name; code, subject, folder and notebook stay unchanged. |
| `set_course_options` |  | Change a course's generation options (requires confirm=True). |
| `set_course_paused` |  | Pause a course (jobs wait) or start it (jobs run; spends quota). Requires confirm=True. |
| `set_course_profile` |  | Update active profile for a course (requires confirm=True). |
| `set_job_options` |  | Set one output's own settings, e.g. {"quiz_questions": 20} (requires confirm=True). |
| `set_job_prompt` |  | Replace a job's prompt (requires confirm=True; affects the next run or regeneration). |
| `set_learning_goals` |  | Set learning goals: lectures per week (1–50) and second-attempt improvement in points (1–100). |
| `set_ui_preferences` |  | Change web preferences, e.g. {"palette": "sage"}; null deletes (requires confirm=True). |
| `split_textbook` |  | Preview or split a textbook into `01 Materials/<book>/ChNN-Title.pdf` (existing chapters kept). |
| `split_textbook_into_folder` |  | Split a textbook into the chosen chapter folder (requires confirm=True). |
| `start_queue` | ✓ | Start parallel worker task queue (requires confirm=True). |
| `suggest_course_reports` |  | Ask Gemini Notebook for AI-suggested report topics. |
| `sync_course_remote_artifacts` |  | Synchronize manually generated Gemini Notebook artifacts to local storage (needs confirm=True). |
| `sync_literature_notebook` |  | Create/reuse the Gemini Literature Notebook and upload downloaded PDFs (requires `confirm=True`). |
| `sync_notes_to_obsidian` |  | Copy selected `.md` notes to the Obsidian / iCloud Vault folder (requires confirm=True). |
| `unarchive_literature` |  | Move an archived literature PDF back to the unarchived folder (requires `confirm=True`). |
| `unfile_item` |  | Move a course file back into `scratch/unarchived/` (requires confirm=True). |
| `upload_course_source` |  | Upload a lecture PDF or local PDF file to a course's Gemini Notebook (requires confirm=True). |

## HTTP 操作

### Artifacts（12）

| 方法 | 路徑 | operationId |
|---|---|---|
| GET | `/api/artifacts/{code}/download/{file_path}` | `download_artifact` |
| GET | `/api/artifacts/{code}/site/{file_path}` | `view_learning_site` |
| GET | `/api/artifacts/{code}/view/{file_path}` | `view_artifact` |
| GET | `/api/courses/{code}/artifacts` | `list_artifacts` |
| GET | `/api/courses/{code}/remote-artifacts` | `list_remote_artifacts` |
| POST | `/api/courses/{code}/remote-artifacts/cinematic-video` | `generate_cinematic_video` |
| POST | `/api/courses/{code}/remote-artifacts/generate` | `generate_scoped_remote_artifact` |
| GET | `/api/courses/{code}/remote-artifacts/suggest-reports` | `suggest_course_reports` |
| DELETE | `/api/courses/{code}/remote-artifacts/{artifact_id}` | `delete_remote_artifact` |
| POST | `/api/courses/{code}/remote-artifacts/{artifact_id}/export` | `export_remote_artifact` |
| POST | `/api/courses/{code}/remote-artifacts/{artifact_id}/retry` | `retry_remote_artifact` |
| POST | `/api/courses/{code}/remote-artifacts/{artifact_id}/revise-slide` | `revise_remote_slide` |

### Courses（25）

| 方法 | 路徑 | operationId |
|---|---|---|
| GET | `/api/courses` | `list_courses` |
| POST | `/api/courses` | `add_courses` |
| POST | `/api/courses/migrate-study-layout` | `migrate_study_layout` |
| POST | `/api/courses/preview` | `preview_courses` |
| GET | `/api/courses/{code}` | `get_course` |
| POST | `/api/courses/{code}/adopt-outputs` | `adopt_existing_outputs` |
| POST | `/api/courses/{code}/archive` | `archive_course` |
| POST | `/api/courses/{code}/lectures/{no}/retry_upload` | `retry_lecture_upload` |
| POST | `/api/courses/{code}/link-notebook` | `link_course_notebook` |
| PUT | `/api/courses/{code}/name` | `set_course_display_name` |
| POST | `/api/courses/{code}/profile` | `update_course_profile` |
| PUT | `/api/courses/{code}/qa/configure` | `configure_chat` |
| POST | `/api/courses/{code}/refine_prompts` | `refine_course_prompts` |
| GET | `/api/courses/{code}/remote-notebooks` | `find_similar_notebooks` |
| POST | `/api/courses/{code}/rename` | `rename_course_code` |
| POST | `/api/courses/{code}/restore` | `restore_course` |
| POST | `/api/courses/{code}/setup` | `setup_course_notebook` |
| GET | `/api/courses/{code}/sources` | `list_course_sources` |
| POST | `/api/courses/{code}/sources` | `upload_course_source` |
| POST | `/api/courses/{code}/sources/research` | `research_course_sources` |
| POST | `/api/courses/{code}/sources/research/import` | `import_research_sources` |
| POST | `/api/courses/{code}/sources/text` | `add_text_source` |
| POST | `/api/courses/{code}/sources/url` | `add_url_source` |
| DELETE | `/api/courses/{code}/sources/{source_id}` | `delete_course_source` |
| POST | `/api/courses/{code}/sync` | `sync_course_from_notebooklm` |

### Dashboard（1）

| 方法 | 路徑 | operationId |
|---|---|---|
| GET | `/` | `get_dashboard` |

### Fonts（3）

| 方法 | 路徑 | operationId |
|---|---|---|
| GET | `/api/fonts` | `list_fonts` |
| POST | `/api/fonts` | `install_google_font` |
| DELETE | `/api/fonts/{slug}` | `delete_font` |

### Learning（15）

| 方法 | 路徑 | operationId |
|---|---|---|
| GET | `/api/courses/{code}/lectures/{lecture_no}/key-points` | `get_key_points` |
| POST | `/api/courses/{code}/lectures/{lecture_no}/key-points` | `generate_key_points` |
| GET | `/api/courses/{code}/lectures/{lecture_no}/source.pdf` | `get_lecture_pdf` |
| GET | `/api/courses/{code}/study/cram-pack` | `get_cram_pack` |
| GET | `/api/courses/{code}/study/memory` | `get_memory_strength` |
| DELETE | `/api/courses/{code}/study/tutor` | `clear_tutor` |
| GET | `/api/courses/{code}/study/tutor` | `get_tutor_history` |
| POST | `/api/courses/{code}/study/tutor` | `ask_tutor` |
| POST | `/api/focus-sessions` | `record_focus_session` |
| GET | `/api/focus-sessions/summary` | `get_focus_summary` |
| GET | `/api/insights` | `get_insights` |
| PUT | `/api/insights/goals` | `set_learning_goals` |
| GET | `/api/study/export.zip` | `export_learning_data` |
| GET | `/api/usage` | `get_feature_usage` |
| POST | `/api/usage` | `record_feature_usage` |

### Literature（17）

| 方法 | 路徑 | operationId |
|---|---|---|
| GET | `/api/literature` | `list_literature` |
| POST | `/api/literature/add` | `add_literature` |
| GET | `/api/literature/export/apa` | `export_literature_apa` |
| GET | `/api/literature/export/report` | `export_literature_report` |
| GET | `/api/literature/notebook` | `get_literature_notebook` |
| POST | `/api/literature/notebook/ask` | `ask_literature_notebook` |
| POST | `/api/literature/notebook/sync` | `sync_literature_notebook` |
| POST | `/api/literature/process` | `process_literature` |
| POST | `/api/literature/reviews/batch` | `batch_literature_reviews` |
| DELETE | `/api/literature/{key}` | `delete_literature` |
| POST | `/api/literature/{key}/import-to-course` | `import_literature_to_course` |
| GET | `/api/literature/{key}/pdf` | `get_literature_pdf` |
| POST | `/api/literature/{key}/refresh` | `refresh_literature` |
| POST | `/api/literature/{key}/reidentify` | `reidentify_literature` |
| POST | `/api/literature/{key}/retry` | `retry_literature` |
| POST | `/api/literature/{key}/review` | `generate_literature_review` |
| POST | `/api/literature/{key}/unarchive` | `unarchive_literature` |

### Maintenance（8）

| 方法 | 路徑 | operationId |
|---|---|---|
| GET | `/api/data/deleted` | `list_expired_deleted` |
| POST | `/api/data/deleted/purge` | `purge_expired_deleted` |
| POST | `/api/data/export` | `export_all_data` |
| GET | `/api/data/exports` | `list_data_exports` |
| GET | `/api/data/exports/{name}/download` | `download_data_export` |
| POST | `/api/data/import` | `import_all_data` |
| GET | `/api/data/import/preview` | `preview_data_import` |
| POST | `/api/system/db-check` | `check_database` |

### Notes（2）

| 方法 | 路徑 | operationId |
|---|---|---|
| GET | `/api/obsidian/candidates` | `list_obsidian_sync_candidates` |
| POST | `/api/obsidian/sync` | `sync_notes_to_obsidian` |

### Preferences（3）

| 方法 | 路徑 | operationId |
|---|---|---|
| GET | `/api/preferences` | `get_ui_preferences` |
| PUT | `/api/preferences` | `set_ui_preferences` |
| POST | `/api/preferences/reset` | `reset_ui_preferences` |

### Q&A Notes（9）

| 方法 | 路徑 | operationId |
|---|---|---|
| GET | `/api/courses/{code}/notes` | `list_qa_notes` |
| POST | `/api/courses/{code}/notes` | `save_qa_note` |
| POST | `/api/courses/{code}/notes/bundle_to_source` | `bundle_qa_notes_to_source` |
| DELETE | `/api/courses/{code}/notes/{note_id}` | `delete_qa_note` |
| PATCH | `/api/courses/{code}/notes/{note_id}/mastery` | `update_note_mastery` |
| PATCH | `/api/courses/{code}/notes/{note_id}/memo` | `update_note_memo` |
| POST | `/api/courses/{code}/notes/{note_id}/push_to_source` | `push_qa_note_to_source` |
| POST | `/api/courses/{code}/qa/ask` | `ask_qa` |
| POST | `/api/courses/{code}/qa/summarize` | `summarize_qa` |

### Queue（7）

| 方法 | 路徑 | operationId |
|---|---|---|
| POST | `/api/courses/{code}/jobs/retry-failed` | `retry_course_failed_jobs` |
| GET | `/api/jobs/{job_id}/prompt` | `get_job_prompt` |
| POST | `/api/jobs/{job_id}/prompt` | `set_job_prompt` |
| POST | `/api/jobs/{job_id}/retry` | `retry_job` |
| POST | `/api/queue/pause` | `pause_queue` |
| POST | `/api/queue/resume` | `resume_queue` |
| POST | `/api/queue/start` | `start_queue` |

### Quiz（1）

| 方法 | 路徑 | operationId |
|---|---|---|
| GET | `/api/courses/{code}/lectures/{no}/quiz/{variant}` | `get_quiz` |

### Remote Import（4）

| 方法 | 路徑 | operationId |
|---|---|---|
| POST | `/api/courses/{code}/download-all` | `download_course_files_locally` |
| GET | `/api/remote-notebooks` | `list_remote_notebooks` |
| POST | `/api/remote-notebooks/{notebook_id}/import` | `import_remote_notebook` |
| GET | `/api/remote-notebooks/{notebook_id}/preview` | `preview_remote_notebook` |

### Settings（17）

| 方法 | 路徑 | operationId |
|---|---|---|
| DELETE | `/api/courses/{code}` | `delete_course` |
| GET | `/api/courses/{code}/artifact-types` | `get_course_artifact_types` |
| PUT | `/api/courses/{code}/artifact-types` | `set_course_artifact_types` |
| POST | `/api/courses/{code}/jobs/regenerate` | `regenerate_artifact` |
| GET | `/api/courses/{code}/options` | `get_course_options` |
| PUT | `/api/courses/{code}/options` | `set_course_options` |
| POST | `/api/courses/{code}/options/copy` | `copy_course_options` |
| POST | `/api/courses/{code}/pause` | `pause_course` |
| POST | `/api/courses/{code}/start` | `start_course` |
| GET | `/api/folders` | `browse_folders` |
| GET | `/api/generation-options` | `get_default_options` |
| GET | `/api/jobs/{job_id}/options` | `get_job_options` |
| PUT | `/api/jobs/{job_id}/options` | `set_job_options` |
| GET | `/api/naming-guide` | `get_naming_guide` |
| GET | `/api/remote-devices` | `list_remote_devices` |
| DELETE | `/api/remote-devices/{device_id}` | `revoke_remote_device` |
| GET | `/api/usage-guide` | `get_usage_guide` |

### Study Plan（6）

| 方法 | 路徑 | operationId |
|---|---|---|
| POST | `/api/courses/{code}/study/explain` | `explain_question` |
| GET | `/api/courses/{code}/study/explanations` | `get_saved_explanations` |
| GET | `/api/courses/{code}/study/plan` | `get_study_plan` |
| POST | `/api/courses/{code}/study/progress` | `mark_study_step` |
| POST | `/api/courses/{code}/study/reviews` | `record_review` |
| GET | `/api/courses/{code}/study/reviews/due` | `get_due_reviews` |

### Study Portal（6）

| 方法 | 路徑 | operationId |
|---|---|---|
| GET | `/api/courses/{code}/study/flashcards` | `get_lecture_flashcards` |
| GET | `/api/courses/{code}/study/history` | `get_study_history` |
| GET | `/api/courses/{code}/study/mistakes` | `get_weaknesses` |
| GET | `/api/courses/{code}/study/mistakes/anki.csv` | `export_weaknesses_anki` |
| POST | `/api/courses/{code}/study/mistakes/{mistake_id}/resolve` | `resolve_weakness` |
| POST | `/api/courses/{code}/study/quiz-attempts` | `record_quiz_attempt` |

### StudyLibrary（11）

| 方法 | 路徑 | operationId |
|---|---|---|
| POST | `/api/study/file` | `file_study_item` |
| GET | `/api/study/layout` | `get_study_layout` |
| GET | `/api/study/lecture-file-issues` | `list_lecture_file_issues` |
| GET | `/api/study/library` | `scan_study_library` |
| POST | `/api/study/library/register` | `register_past_courses` |
| POST | `/api/study/library/register-folder` | `register_study_folder` |
| GET | `/api/study/new-course-folders` | `list_new_course_folders` |
| GET | `/api/study/record` | `get_learning_record` |
| GET | `/api/study/record/export` | `export_learning_record` |
| POST | `/api/study/unfile` | `unfile_study_item` |
| GET | `/api/study/unfiled` | `list_unfiled` |

### System（6）

| 方法 | 路徑 | operationId |
|---|---|---|
| POST | `/api/notebooklm/login` | `notebooklm_login` |
| GET | `/api/notebooklm/quota` | `get_notebooklm_quota` |
| GET | `/api/status` | `get_status` |
| GET | `/api/system/backups` | `list_backups` |
| POST | `/api/system/backups/prune` | `prune_backups` |
| GET | `/api/system/sign-ins` | `get_sign_in_status` |

### Textbooks（5）

| 方法 | 路徑 | operationId |
|---|---|---|
| GET | `/api/courses/{code}/subfolders` | `list_course_subfolders` |
| GET | `/api/courses/{code}/textbooks` | `list_textbooks` |
| POST | `/api/courses/{code}/textbooks/relocate-handouts` | `relocate_handouts` |
| POST | `/api/courses/{code}/textbooks/split` | `split_textbook` |
| GET | `/api/textbooks/pending` | `list_pending_textbooks` |

### notes（30）

| 方法 | 路徑 | operationId |
|---|---|---|
| GET | `/api/notes/chapters/{course_key}` | `list_note_chapters_api_notes_chapters__course_key__get` |
| GET | `/api/notes/content/{course_key}/{chapter_id}` | `read_stitched_note_content_api_notes_content__course_key___chapter_id__get` |
| POST | `/api/notes/export-pdf` | `export_note_pdf_api_notes_export_pdf_post` |
| GET | `/api/notes/file/{course_key}` | `get_course_note_file_api_notes_file__course_key__get` |
| GET | `/api/notes/files/{course_key}` | `list_course_note_files_api_notes_files__course_key__get` |
| GET | `/api/notes/gemini/auth-status` | `get_gemini_auth_status_api_notes_gemini_auth_status_get` |
| POST | `/api/notes/gemini/login` | `start_gemini_login_api_notes_gemini_login_post` |
| POST | `/api/notes/gemini/logout` | `logout_gemini_session_api_notes_gemini_logout_post` |
| POST | `/api/notes/gemini/retention` | `set_gemini_retention_api_notes_gemini_retention_post` |
| POST | `/api/notes/generate` | `generate_chapter_notes_api_notes_generate_post` |
| POST | `/api/notes/import_legacy` | `import_legacy_notes_endpoint_api_notes_import_legacy_post` |
| POST | `/api/notes/pause/{course_key}` | `pause_note_generation_api_notes_pause__course_key__post` |
| GET | `/api/notes/prompts` | `list_note_prompts_api_notes_prompts_get` |
| POST | `/api/notes/prompts/activate` | `post_activate_prompt_version_api_notes_prompts_activate_post` |
| POST | `/api/notes/prompts/ai-draft` | `post_ai_draft_prompt_api_notes_prompts_ai_draft_post` |
| DELETE | `/api/notes/prompts/custom/{step_id}` | `delete_custom_prompt_api_notes_prompts_custom__step_id__delete` |
| PUT | `/api/notes/prompts/custom/{step_id}` | `put_custom_prompt_api_notes_prompts_custom__step_id__put` |
| GET | `/api/notes/prompts/editor/{step_id}` | `get_custom_prompt_editor_api_notes_prompts_editor__step_id__get` |
| POST | `/api/notes/prompts/preview` | `preview_note_prompt_api_notes_prompts_preview_post` |
| POST | `/api/notes/prompts/steps` | `post_create_custom_step_api_notes_prompts_steps_post` |
| POST | `/api/notes/push_to_source` | `push_note_to_source_endpoint_api_notes_push_to_source_post` |
| POST | `/api/notes/resume/{course_key}` | `resume_note_generation_api_notes_resume__course_key__post` |
| GET | `/api/notes/schedule` | `get_note_schedule` |
| POST | `/api/notes/schedule` | `add_note_schedule` |
| GET | `/api/notes/schedule/candidates/{course_key}` | `get_note_schedule_candidates` |
| POST | `/api/notes/schedule/clear-finished` | `clear_note_schedule` |
| POST | `/api/notes/schedule/pause` | `pause_note_schedule` |
| POST | `/api/notes/schedule/resume` | `resume_note_schedule` |
| GET | `/api/notes/status/{course_key}` | `get_note_status_api_notes_status__course_key__get` |
| GET | `/api/notes/view/{course_key}` | `view_course_note_file_api_notes_view__course_key__get` |

## 網頁動作

`$`, `Enter`, `Mod`, `_refreshUnfiledSub`, `addSingleArtifact`, `addTextSourceUi`, `addUrlSourceUi`, `aiDraftNotePrompt`, `applyMindmapPreset`, `applyNotesSearch`, `askTutorAbout`, `browseFolder`, `browseFolderUp`, `bundleSelectedNotesToSource`, `changeNotesMasteryFilter`, `clearFinishedNoteSchedule`, `clearOfflineData`, `clearTutor`, `clearVisiblePagePencil`, `closeAddModalSafely`, `closeCopyOptionsModal`, `closeJobOptionsModal`, `closeNamingModal`, `closePromptModal`, `closeUsageModal`, `collectExplanationAsNote`, `configureQaChatStyle`, `confirmAddFolders`, `copyLayoutTuneDiff`, `copyNoteMarkdown`, `copyNotePrompt`, `createNewCustomStep`, `cycleReaderZoom`, `deleteActivePromptVersion`, `deleteCourse`, `deleteCourseNote`, `deleteNotebookSource`, `deleteRemoteArtifactUi`, `dismissPendingTextbook`, `downloadAllCourseFilesNow`, `downloadFlashcardsAnki`, `downloadWeaknessAnki`, `event`, `executeReverseImport`, `expandQaToStudioTab`, `exportAllData`, `exportCurrentNotePdf`, `exportRemoteArtifactUi`, `fileLibraryItem`, `generateCinematicVideoUi`, `generateCramBundle`, `generateCustomReportUi`, `generateFromSelectedSourcesUi`, `generateKeyPoints`, `go`, `goToStep`, `hideSelectedFeatures`, `highlightQaCitationInPdf`, `importDataFile`, `jumpToLastReadPage`, `jumpToQaCitation`, `jumpToReaderPage`, `jumpToStudyLecture`, `loadCourseRemoteArtifacts`, `loadCourseRemoteNotebooks`, `loadCourseSources`, `loadLearningRecordView`, `loadNoteGenCourses`, `loadNoteScheduleCandidates`, `loadObsidianCandidates`, `loadPromptEditorForSelectedStep`, `loadQuizForChapter`, `loadRemoteDevices`, `loadRemoteNotebooksForNotesGen`, `loadRemoteNotebooksList`, `loadReportInViewer`, `loadSignInStatus`, `loadStitchedNoteContent`, `logoutGeminiWeb`, `markStep`, `nextFlashcard`, `onNoteGenCourseSelect`, `onNoteGenLectureSelect`, `onNoteGenNotebookSelect`, `onPromptVersionChange`, `onSubfolderPick`, `openAddCourseForFolder`, `openAddModal`, `openAdoptOutputsFlow`, `openCopyOptionsModal`, `openCourseDisplayNameFlow`, `openCourseProfileFlow`, `openExamSetting`, `openJobOptions`, `openLecture`, `openNamingModal`, `openNotesAndGenerate`, `openOtherNoteFile`, `openPromptEditor`, `openRelocateHandoutsFlow`, `openRenameCourseFlow`, `openStudyNoteStudioFile`, `openTextbookSplitFlow`, `pauseNoteGeneration`, `pauseQueue`, `pickCurrentFolder`, `pickStudyCourse`, `playCramAudioQueue`, `practiseLecture`, `prevFlashcard`, `previewFolders`, `previewNotePrompt`, `previewRemoteNotebookUi`, `pruneOldBackups`, `purgeExpiredDeleted`, `pushCurrentNoteToNotebook`, `pushSingleNoteToSource`, `rateCurrentFlashcard`, `readerZoom`, `refinePrompts`, `refreshCramPack`, `refreshNoteGenStatus`, `regenerateArtifact`, `registerLibraryCourseFromCard`, `registerLibraryCourses`, `registerLibraryFolder`, `reloadActiveQuiz`, `reloadPage`, `removePickedFolder`, `removeReaderBookmark`, `researchSourcesUi`, `resetCourseOptions`, `resetLayoutTunes`, `resetMindmapStyle`, `resetQaConversation`, `resolveMistake`, `resumeNoteGeneration`, `resumeQueue`, `resumeQuota`, `retryFailedJobs`, `retryJob`, `retryRemoteArtifactUi`, `retryWrongOnly`, `revealChoices`, `reviseRemoteSlideUi`, `revokeRemoteDevice`, `runDbCheck`, `saveArtifactSelection`, `saveCourseOptions`, `saveCustomNotePrompt`, `saveGeminiRetention`, `saveLearningGoals`, `saveNoteMemo`, `savePrompt`, `saveSingleQaMessage`, `selectChoice`, `selectGeneratedChapter`, `selectNotesTagPill`, `selectStudyLecture`, `sendMindmapCmd`, `sendQaQuestion`, `sendTutor`, `setConfidence`, `setCoursePaused`, `setHideChoices`, `setMindmapStyleOption`, `setPreset`, `setupCourse`, `showMistake`, `shuffleFlashcards`, `startGeminiWebLogin`, `startMixedReview`, `startMockTimer`, `startNoteChapterGeneration`, `startNoteSchedule`, `startNotebookLogin`, `startQueue`, `startReviewSession`, `stepQuizQuestion`, `stepStudyLecture`, `submitCopyOptions`, `submitQuizAttempt`, `suggestRemoteReportsUi`, `summarizeQaConversation`, `switchAddMode`, `switchStudyTab`, `syncFromNotebookLM`, `syncRemoteArtifactsNow`, `syncSelectedObsidianNotes`, `toggleAdvancedTools`, `toggleArtifactGroup`, `toggleBmMenu`, `toggleCourseArchived`, `toggleCramMode`, `toggleFlipCard`, `toggleKpViewMode`, `toggleLayoutGuides`, `toggleLayoutTuneMode`, `toggleMindmapStylePop`, `toggleMultiPref`, `toggleNoteMastery`, `toggleNoteSchedulePause`, `toggleNoteSelection`, `toggleNotesCrossCourse`, `toggleObsidianAll`, `toggleOnboardingCollapse`, `toggleQaDrawer`, `toggleQaWebSearch`, `toggleReaderBookmark`, `toggleReaderComments`, `toggleReaderFilterImportant`, `toggleReaderNightMode`, `toggleReaderPencilMode`, `toggleShowArchivedCourses`, `toggleStudySideCollapse`, `unfileLibraryItem`, `uploadCustomSourcePdf`, `uploadLectureSource`, `viewCourseDetail`, `wizardStepBy`
