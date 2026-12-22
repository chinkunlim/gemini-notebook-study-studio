# ISSUE-106：NotebookLMAdapter.download_artifact_by_kind 參數與協定不符導致遠端同步全部失敗

- **狀態**：Fixed
- **日期**：2026-12-21
- **Agent**：`antigravity`
- **相關**：`adapters/notebooklm/client.py`、`adapters/notebooklm/artifact_files.py`、`services/sync_service.py`

## 1. 症狀

呼叫 `POST /api/courses/{code}/sync`（`SyncService.sync_course`）時，所有遠端產出皆回傳 `synced_count: 0`，並在 `app.log` 出現：
`NotebookLMAdapter.download_artifact_by_kind() got an unexpected keyword argument 'output_path'`。

## 2. 根因

`NotebookLMArtifactProtocol`、`ArtifactFiles.download_artifact_by_kind` 與 `SyncService._download_and_enqueue` 皆使用 `(notebook_id, artifact_id, kind, output_path: str)`，唯獨 `NotebookLMAdapter.download_artifact_by_kind` 錯寫成 `(..., output_dir: Path, title: str = "")` 並把不存在的 `title=` 傳給 `self.files.download_artifact_by_kind`。

## 3. 解法與防線

1. 將 `NotebookLMAdapter.download_artifact_by_kind` 修正為 `(notebook_id, artifact_id, kind, output_path: str)`，與 `NotebookLMArtifactProtocol` 及 `ArtifactFiles` 完全對齊。
2. 於 `tests/test_studio_sites_comics.py` 新增 `test_adapter_download_artifact_by_kind_matches_protocol` 鎖定簽章。
