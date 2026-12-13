"""User-customizable multi-version modular prompts and extra steps under DATA_DIR (SPEC-043)."""

from __future__ import annotations

import json
import logging
import re
import shutil
from pathlib import Path
from typing import Any

from notebooklm_batch_studio.domain.note_pipeline import STANDARD_NOTE_STEPS, NotePipelineStep
from notebooklm_batch_studio.domain.path_safety import validate_path_segment
from notebooklm_batch_studio.services.notes.custom_prompt_ai import (
    build_custom_step_skeleton,
    ensure_required_placeholders,
)
from notebooklm_batch_studio.services.notes.module_prompts import (
    DEFAULT_PROMPT_DIR,
    MODULE_PROMPT_FILES,
    ModulePromptError,
    extract_prompt_template,
    resolve_prompt_path,
)

logger = logging.getLogger(__name__)

_STEP_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{1,39}$")


def _load_json(path: Path, default: Any) -> Any:
    """Read JSON from `path` returning `default` when missing or corrupt.

    Args:
        path: JSON file path.
        default: Fallback value.

    Returns:
        Parsed JSON object or `default`.
    """
    if not path.is_file():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, ValueError):
        return default


def _save_json(path: Path, payload: Any) -> None:
    """Write JSON atomically under `path`.

    Args:
        path: Target JSON file path.
        payload: JSON-serializable object.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def load_custom_steps(override_dir: Path | None) -> list[dict[str, str]]:
    """Return user-defined extra prompt steps from `custom_steps.json`.

    Args:
        override_dir: Directory storing user prompt overrides.

    Returns:
        List of `{step_id, title, prompt_file}` dicts.
    """
    if override_dir is None:
        return []
    raw = _load_json(override_dir / "custom_steps.json", [])
    return [row for row in raw if isinstance(row, dict) and row.get("step_id")]


def build_custom_pipeline_steps(override_dir: Path | None) -> list[NotePipelineStep]:
    """Convert `custom_steps.json` entries into `NotePipelineStep` objects.

    Args:
        override_dir: Directory storing user prompt overrides.

    Returns:
        List of `NotePipelineStep` instances.
    """
    return [
        NotePipelineStep(
            step_id=row["step_id"],
            title=row.get("title") or row["step_id"],
            prompt_file=row.get("prompt_file") or f"{row['step_id']}_spec.md",
        )
        for row in load_custom_steps(override_dir)
    ]


def select_pipeline_steps(
    steps_override: list[str] | None, override_dir: Path | None = None
) -> list[NotePipelineStep]:
    """Return ordered pipeline steps (standard + custom), filtered by `steps_override`.

    Args:
        steps_override: Optional list of step IDs such as `["03_qec"]`.
        override_dir: Optional directory containing `custom_steps.json`.

    Returns:
        Ordered list of `NotePipelineStep` items to execute.
    """
    all_steps = list(STANDARD_NOTE_STEPS) + build_custom_pipeline_steps(override_dir)
    if not steps_override:
        return all_steps
    wanted = set(steps_override)
    return [step for step in all_steps if step.step_id in wanted]


def _step_title(step_id: str, override_dir: Path) -> str:
    """Return human-readable title for a standard or custom step ID.

    Args:
        step_id: Pipeline step identifier.
        override_dir: Directory storing user prompt overrides.

    Returns:
        Step title string.
    """
    for step in STANDARD_NOTE_STEPS:
        if step.step_id == step_id:
            return step.title
    for row in load_custom_steps(override_dir):
        if row["step_id"] == step_id:
            return row.get("title") or step_id
    return step_id


def _prompt_filename(step_id: str, override_dir: Path) -> str:
    """Return prompt `.md` filename for a standard or custom step ID.

    Args:
        step_id: Pipeline step identifier.
        override_dir: Directory storing user prompt overrides.

    Returns:
        Prompt filename.

    Raises:
        ModulePromptError: When `step_id` is neither standard nor custom.
    """
    if step_id in MODULE_PROMPT_FILES:
        return MODULE_PROMPT_FILES[step_id]
    for row in load_custom_steps(override_dir):
        if row["step_id"] == step_id:
            return row.get("prompt_file") or f"{step_id}_spec.md"
    raise ModulePromptError(f"Unknown step_id: {step_id}")


def _versions_dir(override_dir: Path, step_id: str) -> Path:
    """Return safe directory holding named versions for `step_id`.

    Args:
        override_dir: Root custom prompt directory.
        step_id: Validated step ID.

    Returns:
        Path to `versions/<step_id>/`.
    """
    validate_path_segment(step_id, "step_id")
    return override_dir / "versions" / step_id


def _load_active_map(override_dir: Path) -> dict[str, str]:
    """Load `{step_id: active_version_name}` from `active.json`.

    Args:
        override_dir: Root custom prompt directory.

    Returns:
        Dictionary mapping step IDs to active version names.
    """
    data = _load_json(override_dir / "active.json", {})
    return dict(data.get("active_versions", {})) if isinstance(data, dict) else {}


def _save_active_map(override_dir: Path, active_map: dict[str, str]) -> None:
    """Persist `{step_id: active_version_name}` to `active.json`.

    Args:
        override_dir: Root custom prompt directory.
        active_map: Active version mapping.
    """
    _save_json(override_dir / "active.json", {"active_versions": active_map})


def _wrap_prompt_md(step_id: str, title: str, template_body: str) -> str:
    """Wrap an edited template body into a valid modular prompt `.md` file.

    Args:
        step_id: Pipeline step identifier.
        title: Human-readable title.
        template_body: Prompt template text.

    Returns:
        Markdown file contents.
    """
    return f"# {step_id} — {title}\n\n## Gemini 提示詞\n\n````text\n{template_body.strip()}\n````\n"


def get_prompt_editor_state(
    step_id: str,
    override_dir: Path,
    prompt_dir: Path | None = None,
) -> dict[str, Any]:
    """Read the active prompt template, custom status, and all saved named versions.

    Args:
        step_id: Pipeline step identifier (standard or custom).
        override_dir: Directory storing user-customized prompt `.md` files.
        prompt_dir: Optional bundled prompt directory override.

    Returns:
        Dictionary with `step_id`, `title`, `is_custom`, `is_custom_step`,
        `active_version`, `versions`, `template`, `bundled_path`, `custom_path`.
    """
    filename = _prompt_filename(step_id, override_dir)
    is_custom_step = step_id not in MODULE_PROMPT_FILES
    bundled_path = (prompt_dir or DEFAULT_PROMPT_DIR) / filename
    custom_path = override_dir / filename
    vdir = _versions_dir(override_dir, step_id)
    versions = sorted(p.stem for p in vdir.glob("*.md")) if vdir.is_dir() else []
    active_map = _load_active_map(override_dir)
    active_version = active_map.get(step_id, "custom" if custom_path.is_file() else "default")
    active_path = resolve_prompt_path(step_id, prompt_dir=prompt_dir, override_dir=override_dir)
    template = extract_prompt_template(active_path)
    return {
        "step_id": step_id,
        "title": _step_title(step_id, override_dir),
        "is_custom": custom_path.is_file(),
        "is_custom_step": is_custom_step,
        "active_version": active_version,
        "versions": versions,
        "template": template,
        "bundled_path": str(bundled_path),
        "custom_path": str(custom_path),
    }


def save_custom_prompt(
    step_id: str,
    template_body: str,
    override_dir: Path,
    prompt_dir: Path | None = None,
    version_name: str = "我的自訂版",
) -> dict[str, Any]:
    """Save a named custom prompt version and set it active for `step_id`.

    Args:
        step_id: Pipeline step identifier.
        template_body: Edited prompt template body.
        override_dir: Directory storing user-customized prompt `.md` files.
        prompt_dir: Optional bundled prompt directory override.
        version_name: User-chosen version label (default `我的自訂版`).

    Returns:
        Updated prompt editor state dict.

    Raises:
        ModulePromptError: If `template_body` is empty or `version_name` is invalid.
    """
    filename = _prompt_filename(step_id, override_dir)
    cleaned = (template_body or "").strip()
    if not cleaned:
        raise ModulePromptError("提示詞內容不可為空。")
    cleaned = ensure_required_placeholders(step_id, cleaned)
    clean_ver = (version_name or "我的自訂版").strip()
    validate_path_segment(clean_ver, "version_name")
    content = _wrap_prompt_md(step_id, _step_title(step_id, override_dir), cleaned)

    vdir = _versions_dir(override_dir, step_id)
    vdir.mkdir(parents=True, exist_ok=True)
    (vdir / f"{clean_ver}.md").write_text(content, encoding="utf-8")

    override_dir.mkdir(parents=True, exist_ok=True)
    (override_dir / filename).write_text(content, encoding="utf-8")
    active_map = _load_active_map(override_dir)
    active_map[step_id] = clean_ver
    _save_active_map(override_dir, active_map)
    logger.info("Saved custom prompt step=%s version=%s", step_id, clean_ver)
    return get_prompt_editor_state(step_id, override_dir=override_dir, prompt_dir=prompt_dir)


def activate_prompt_version(
    step_id: str,
    version_name: str,
    override_dir: Path,
    prompt_dir: Path | None = None,
) -> dict[str, Any]:
    """Switch the active prompt version for `step_id` (`default` or a saved named version).

    Args:
        step_id: Pipeline step identifier.
        version_name: `default` (for bundled) or saved version name.
        override_dir: Directory storing user-customized prompt `.md` files.
        prompt_dir: Optional bundled prompt directory override.

    Returns:
        Updated prompt editor state dict.

    Raises:
        ModulePromptError: When the requested version file does not exist.
    """
    filename = _prompt_filename(step_id, override_dir)
    custom_path = override_dir / filename
    active_map = _load_active_map(override_dir)
    if version_name == "default":
        if step_id not in MODULE_PROMPT_FILES:
            raise ModulePromptError("自訂步驟沒有原廠預設版本。")
        if custom_path.is_file():
            custom_path.unlink()
        active_map.pop(step_id, None)
        _save_active_map(override_dir, active_map)
        return get_prompt_editor_state(step_id, override_dir=override_dir, prompt_dir=prompt_dir)

    validate_path_segment(version_name, "version_name")
    ver_file = _versions_dir(override_dir, step_id) / f"{version_name}.md"
    if not ver_file.is_file():
        raise ModulePromptError(f"找不到版本：{version_name}")
    override_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ver_file, custom_path)
    active_map[step_id] = version_name
    _save_active_map(override_dir, active_map)
    logger.info("Activated prompt step=%s version=%s", step_id, version_name)
    return get_prompt_editor_state(step_id, override_dir=override_dir, prompt_dir=prompt_dir)


def reset_custom_prompt(
    step_id: str,
    override_dir: Path,
    prompt_dir: Path | None = None,
    version_name: str = "",
) -> dict[str, Any]:
    """Delete a saved named version, or revert `step_id` back to the bundled default.

    Args:
        step_id: Pipeline step identifier.
        override_dir: Directory storing user-customized prompt `.md` files.
        prompt_dir: Optional bundled prompt directory override.
        version_name: Optional specific saved version to delete; empty reverts active to default.

    Returns:
        Updated prompt editor state dict.
    """
    if version_name and version_name != "default":
        validate_path_segment(version_name, "version_name")
        ver_file = _versions_dir(override_dir, step_id) / f"{version_name}.md"
        if ver_file.is_file():
            ver_file.unlink()
        active_map = _load_active_map(override_dir)
        if active_map.get(step_id) == version_name:
            if step_id in MODULE_PROMPT_FILES:
                return activate_prompt_version(step_id, "default", override_dir, prompt_dir=prompt_dir)
            active_map.pop(step_id, None)
            _save_active_map(override_dir, active_map)
        return get_prompt_editor_state(step_id, override_dir=override_dir, prompt_dir=prompt_dir)
    return activate_prompt_version(step_id, "default", override_dir, prompt_dir=prompt_dir)


def create_custom_step(
    step_id: str,
    title: str,
    template_body: str,
    override_dir: Path,
    prompt_dir: Path | None = None,
) -> dict[str, Any]:
    """Create a brand-new user prompt step (e.g. `09_clinical_case`) appended after `01`–`08`.

    Args:
        step_id: New step identifier matching `^[a-z0-9][a-z0-9_-]{1,39}$`.
        title: Human-readable step title.
        template_body: Prompt template body.
        override_dir: Directory storing user-customized prompt `.md` files.
        prompt_dir: Optional bundled prompt directory override.

    Returns:
        Prompt editor state dict for the new step.

    Raises:
        ModulePromptError: If `step_id` is invalid, already exists, or inputs are empty.
    """
    clean_id = (step_id or "").strip().lower()
    if not _STEP_ID_RE.match(clean_id):
        raise ModulePromptError("步驟代號僅限小寫英文、數字、底線與減號（例如 09_clinical_case）。")
    existing_ids = set(MODULE_PROMPT_FILES) | {r["step_id"] for r in load_custom_steps(override_dir)}
    if clean_id in existing_ids:
        raise ModulePromptError(f"步驟代號已存在：{clean_id}")
    clean_title = (title or "").strip() or clean_id
    body = (template_body or "").strip() or build_custom_step_skeleton(clean_id, clean_title)
    steps = load_custom_steps(override_dir)
    steps.append({"step_id": clean_id, "title": clean_title, "prompt_file": f"{clean_id}_spec.md"})
    _save_json(override_dir / "custom_steps.json", steps)
    return save_custom_prompt(clean_id, body, override_dir, prompt_dir=prompt_dir, version_name="初始版本")
