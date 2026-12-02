"""Plan assignment folders, restores and legacy note imports for consolidation (ADR-015, SPEC-030 R8)."""

from __future__ import annotations

import logging
from pathlib import Path

from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.config.study_layout import CategoryRole
from notebooklm_batch_studio.domain.exceptions import NotFoundError
from notebooklm_batch_studio.domain.models import Course
from notebooklm_batch_studio.domain.path_safety import is_within
from notebooklm_batch_studio.domain.study_hierarchy import (
    resolve_category_dir,
    resolve_note_studio_dir,
)
from notebooklm_batch_studio.services.legacy_consolidation_ops import (
    ActionType,
    ConsolidationRequest,
    ConsolidationStep,
)
from notebooklm_batch_studio.services.notes.note_sync import (
    format_legacy_notes_note,
    list_legacy_final_pdf_files,
    list_legacy_markdown_files,
)

logger = logging.getLogger(__name__)


def resolve_under(base: Path, raw: str) -> Path:
    """Resolve `raw` safely inside `base` while preserving `base`'s path prefix style.

    Args:
        base: Root containment directory.
        raw: Relative or absolute path string.

    Returns:
        Normalized `Path` inside `base`.

    Raises:
        ValueError: When `raw` escapes `base`.
    """
    candidate = Path(raw) if Path(raw).is_absolute() else (base / raw)
    resolved, base_resolved = candidate.resolve(), base.resolve()
    if not is_within(resolved, base_resolved):
        raise ValueError(f"路徑超出允許目錄 {base}：{raw}")
    return base if resolved == base_resolved else (base / resolved.relative_to(base_resolved))


def _target_for_spec(
    config: AppConfig,
    request: ConsolidationRequest,
    code_to_dir: dict[str, Path],
    target_spec: tuple[str, CategoryRole, str],
) -> tuple[str, Path, str]:
    """Resolve destination path and descriptive category string for an assign/restore target.

    Args:
        config: Application configuration.
        request: Consolidation request carrying `code_maps`.
        code_to_dir: Resolved course code -> `study_dir` lookup.
        target_spec: Tuple of `(course_code, CategoryRole, subfolder)`.

    Returns:
        `(mapped_code, dest_dir, label_suffix)` tuple.

    Raises:
        ValueError: When target course code lacks a resolved `study_dir`.
    """
    raw_code, role, subfolder = target_spec
    mapped = request.code_maps.get(raw_code, raw_code)
    course_dir = code_to_dir.get(mapped) or code_to_dir.get(raw_code)
    if course_dir is None:
        raise NotFoundError(f"找不到課程 {raw_code} 的 study 資料夾")
    cat_name = config.study_layout.names[role]
    dest_dir = resolve_category_dir(course_dir, cat_name, subfolder, config.study_layout)
    return mapped, dest_dir, f"{cat_name}/{subfolder}".rstrip("/")


def plan_assignments(
    config: AppConfig, request: ConsolidationRequest, code_to_dir: dict[str, Path]
) -> tuple[list[ConsolidationStep], set[Path]]:
    """Plan explicit `--assign PATH=CODE:ROLE[/SUB]` moves (or copies when inside `deleted/`).

    Args:
        config: Application configuration.
        request: Consolidation request payload.
        code_to_dir: Post-rename course code -> `study_dir` lookup.

    Returns:
        Tuple of `(steps, assigned_resolved_paths)`.
    """
    steps: list[ConsolidationStep] = []
    assigned: set[Path] = set()
    deleted_root = config.deleted_dir.resolve()
    for src_raw, raw_code, role, subfolder in request.assignments:
        src_path = resolve_under(config.data_dir, src_raw)
        assigned.add(src_path.resolve())
        mapped, dest_dir, label = _target_for_spec(config, request, code_to_dir, (raw_code, role, subfolder))
        target_path = (dest_dir / src_path.name) if src_path.is_file() else dest_dir
        is_deleted = is_within(src_path.resolve(), deleted_root)
        action: ActionType = "copy" if is_deleted else "move"
        note = (
            f"從 deleted 複製還原至 {mapped} {label}（保留原檔）"
            if is_deleted
            else f"指派至 {mapped} {label}"
        )
        steps.append(ConsolidationStep(action, str(src_path), str(target_path), note))
    return steps, assigned


def plan_restores(
    config: AppConfig, request: ConsolidationRequest, code_to_dir: dict[str, Path]
) -> list[ConsolidationStep]:
    """Plan explicit `--restore PATH=CODE:ROLE[/SUB]` non-destructive copy steps from `deleted/`.

    Args:
        config: Application configuration.
        request: Consolidation request payload carrying `restores`.
        code_to_dir: Post-rename course code -> `study_dir` lookup.

    Returns:
        List of `copy` `ConsolidationStep` entries.
    """
    steps: list[ConsolidationStep] = []
    for src_raw, raw_code, role, subfolder in request.restores:
        src_path = resolve_under(config.data_dir, src_raw)
        mapped, dest_dir, label = _target_for_spec(config, request, code_to_dir, (raw_code, role, subfolder))
        target_path = (dest_dir / src_path.name) if src_path.is_file() else dest_dir
        note = f"從 deleted 複製還原至 {mapped} {label}（保留原檔）"
        steps.append(ConsolidationStep("copy", str(src_path), str(target_path), note))
    return steps


def _match_notes_course(
    folder_name: str, request: ConsolidationRequest, code_to_dir: dict[str, Path], courses: list[Course]
) -> Path | None:
    """Resolve a legacy NoteStudio subfolder name to a target course `study_dir`.

    Args:
        folder_name: Legacy NoteStudio folder name.
        request: Consolidation request.
        code_to_dir: Resolved course code -> `study_dir` map.
        courses: Registered courses.

    Returns:
        Matched course `study_dir`, or None when unmapped.
    """
    explicit = request.note_course_maps.get(folder_name)
    if explicit:
        mapped = request.code_maps.get(explicit, explicit)
        if mapped in code_to_dir:
            return code_to_dir[mapped]
    for c in courses:
        target_dir = code_to_dir.get(c.code)
        if target_dir and (folder_name == c.name or folder_name in target_dir.name or c.name in folder_name):
            return target_dir
    return None


def plan_legacy_notes(
    config: AppConfig, request: ConsolidationRequest, code_to_dir: dict[str, Path], courses: list[Course]
) -> list[ConsolidationStep]:
    """Plan imports of legacy `note-studio` `.md` and final `.pdf` files into `03 Notes/NoteStudio/`.

    Args:
        config: Application configuration.
        request: Consolidation request.
        code_to_dir: Resolved course code -> `study_dir` map.
        courses: Registered courses.

    Returns:
        List of `import_notes` or `inventory` steps.
    """
    ns_root = config.legacy_note_studio_dir
    if not ns_root or not ns_root.is_dir():
        return []
    steps: list[ConsolidationStep] = []
    for folder in sorted(ns_root.iterdir()):
        if not folder.is_dir() or folder.name.startswith("."):
            continue
        mds, pdfs = list_legacy_markdown_files(folder), list_legacy_final_pdf_files(folder)
        if not mds and not pdfs:
            continue
        target_course = _match_notes_course(folder.name, request, code_to_dir, courses)
        if target_course is None:
            note = format_legacy_notes_note(len(mds), len(pdfs), matched=False)
            steps.append(ConsolidationStep("inventory", str(folder), "(未對照到課程)", note))
            continue
        note = format_legacy_notes_note(len(mds), len(pdfs), matched=True)
        steps.append(
            ConsolidationStep("import_notes", str(folder), str(resolve_note_studio_dir(target_course)), note)
        )
    return steps
