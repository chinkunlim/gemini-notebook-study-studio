"""User-customizable modular prompt management stored under DATA_DIR (SPEC-043)."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from notebooklm_batch_studio.domain.note_pipeline import STANDARD_NOTE_STEPS
from notebooklm_batch_studio.services.notes.module_prompts import (
    DEFAULT_PROMPT_DIR,
    MODULE_PROMPT_FILES,
    ModulePromptError,
    extract_prompt_template,
    resolve_prompt_path,
)

logger = logging.getLogger(__name__)


def _step_title(step_id: str) -> str:
    """Return human-readable title for a standard step ID.

    Args:
        step_id: Pipeline step identifier.

    Returns:
        Step title string, or `step_id` if unknown.
    """
    for step in STANDARD_NOTE_STEPS:
        if step.step_id == step_id:
            return step.title
    return step_id


def get_prompt_editor_state(
    step_id: str,
    override_dir: Path,
    prompt_dir: Path | None = None,
) -> dict[str, Any]:
    """Read the editable prompt template and whether a user custom version is active.

    Args:
        step_id: Pipeline step identifier (e.g. `01_mindmap`).
        override_dir: Directory storing user-customized prompt `.md` files.
        prompt_dir: Optional bundled prompt directory override.

    Returns:
        Dictionary with `step_id`, `title`, `is_custom`, `template`, `bundled_path`, `custom_path`.

    Raises:
        ModulePromptError: If `step_id` is unknown or template is invalid.
    """
    if step_id not in MODULE_PROMPT_FILES:
        raise ModulePromptError(f"Unknown step_id: {step_id}")
    filename = MODULE_PROMPT_FILES[step_id]
    bundled_path = (prompt_dir or DEFAULT_PROMPT_DIR) / filename
    custom_path = override_dir / filename
    active_path = resolve_prompt_path(step_id, prompt_dir=prompt_dir, override_dir=override_dir)
    template = extract_prompt_template(active_path)
    return {
        "step_id": step_id,
        "title": _step_title(step_id),
        "is_custom": custom_path.is_file(),
        "template": template,
        "bundled_path": str(bundled_path),
        "custom_path": str(custom_path),
    }


def save_custom_prompt(
    step_id: str,
    template_body: str,
    override_dir: Path,
    prompt_dir: Path | None = None,
) -> dict[str, Any]:
    """Save a user-customized prompt version under `override_dir` without touching bundled files.

    Args:
        step_id: Pipeline step identifier.
        template_body: Edited prompt template body (supports `{{COURSE_NAME}}`, etc.).
        override_dir: Directory storing user-customized prompt `.md` files.
        prompt_dir: Optional bundled prompt directory override.

    Returns:
        Updated prompt editor state dict from `get_prompt_editor_state`.

    Raises:
        ModulePromptError: If `step_id` is unknown or `template_body` is empty.
    """
    if step_id not in MODULE_PROMPT_FILES:
        raise ModulePromptError(f"Unknown step_id: {step_id}")
    cleaned = (template_body or "").strip()
    if not cleaned:
        raise ModulePromptError("提示詞內容不可為空。")
    override_dir.mkdir(parents=True, exist_ok=True)
    custom_path = override_dir / MODULE_PROMPT_FILES[step_id]
    title = _step_title(step_id)
    content = f"# {step_id} — {title}（使用者自訂版本）\n\n## Gemini 提示詞\n\n````text\n{cleaned}\n````\n"
    custom_path.write_text(content, encoding="utf-8")
    logger.info("Saved custom prompt for step=%s to %s", step_id, custom_path)
    return get_prompt_editor_state(step_id, override_dir=override_dir, prompt_dir=prompt_dir)


def reset_custom_prompt(
    step_id: str,
    override_dir: Path,
    prompt_dir: Path | None = None,
) -> dict[str, Any]:
    """Delete a user's custom prompt override so the step reverts to the bundled default.

    Args:
        step_id: Pipeline step identifier.
        override_dir: Directory storing user-customized prompt `.md` files.
        prompt_dir: Optional bundled prompt directory override.

    Returns:
        Updated prompt editor state dict (`is_custom=False`).

    Raises:
        ModulePromptError: If `step_id` is unknown.
    """
    if step_id not in MODULE_PROMPT_FILES:
        raise ModulePromptError(f"Unknown step_id: {step_id}")
    custom_path = override_dir / MODULE_PROMPT_FILES[step_id]
    if custom_path.is_file():
        custom_path.unlink()
        logger.info("Reset custom prompt for step=%s (removed %s)", step_id, custom_path)
    return get_prompt_editor_state(step_id, override_dir=override_dir, prompt_dir=prompt_dir)
