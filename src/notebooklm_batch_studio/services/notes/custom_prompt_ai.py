"""Standard prompt skeleton and AI-assisted prompt drafting for custom Note Studio steps (SPEC-043)."""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)


def ensure_required_placeholders(step_id: str, template_body: str) -> str:
    """Ensure `{{COURSE_NAME}}` and `{{CHAPTER_ID}}` stay intact so the pipeline never breaks.

    Args:
        step_id: Pipeline step identifier.
        template_body: User or AI-authored template text.

    Returns:
        Template text guaranteed to contain the required placeholders.
    """
    if "{{COURSE_NAME}}" in template_body and "{{CHAPTER_ID}}" in template_body:
        return template_body
    header = (
        f"【輸入資料】\n科目：{{{{COURSE_NAME}}}}\n章節：{{{{CHAPTER_ID}}}} {{{{CHAPTER_TITLE}}}}\n"
        f"模組：{step_id}\n\n"
    )
    return header + template_body


def build_custom_step_skeleton(step_id: str, title: str, goal: str = "") -> str:
    """Return a compliant modular prompt skeleton with placeholders and formatting rules.

    Args:
        step_id: Step identifier (e.g. `09_clinical_case`).
        title: Human-readable module title.
        goal: Optional user description of what this module should produce.

    Returns:
        Ready-to-use Markdown prompt template string.
    """
    focus = (goal or "").strip() or f"為本章整理「{title}」重點內容"
    return (
        "【角色設定】\n"
        "你是一位頂級學科專家與出版級教材架構師。請精讀本對話已上傳的課本教材 PDF。\n\n"
        "【輸入資料】\n"
        "科目：{{COURSE_NAME}}\n"
        "章節：{{CHAPTER_ID}} {{CHAPTER_TITLE}}\n\n"
        "【產出要求】\n"
        f"1. 標題寫：`# 模組：【{title}】`（步驟代號：{step_id}）\n"
        f"2. 核心任務：{focus}\n"
        "3. 格式規範：\n"
        "   - 標題（`#`/`##`/`###`）不計入內容層級。\n"
        "   - 正文條列一律使用標準 2 空白縮排 `- `，最多不超過 5 層（禁止用一、(一)、1. 充當縮排）。\n"
        "   - 數學公式一律使用 LaTeX（`$...$` 或 `$$...$$`），分數務必用 `\\dfrac{分子}{分母}`。\n\n"
        "【邊界】\n"
        "嚴禁杜撰課本沒有的內容；核心定義請標註課本頁碼 `(p.xx)`。"
    )


def _build_meta_prompt(goal: str, title: str, skeleton: str, base_template: str) -> str:
    """Build the meta-prompt instructing an LLM to produce a compliant module prompt.

    Args:
        goal: User goal string.
        title: Step title.
        skeleton: Standard compliant skeleton.
        base_template: Optional existing template to refine.

    Returns:
        Formatted meta-prompt string.
    """
    ref_block = f"\n\n【參考原版提示詞】\n{base_template.strip()}" if base_template.strip() else ""
    return (
        "請幫我撰寫（或改寫）一份給 Gemini 使用的學習筆記模組提示詞，必須嚴格保留以下框架：\n"
        "1. 必須保留佔位符 `{{COURSE_NAME}}`、`{{CHAPTER_ID}}`、`{{CHAPTER_TITLE}}`。\n"
        "2. 要求模型只輸出純 Markdown，正文只用 2 空白縮排 `- `（最多 5 層），公式用 `\\dfrac{a}{b}`。\n"
        "3. 不要在提示詞裡自己加 `===END===`（程式會統一自動附加）。\n"
        f"4. 使用者需求：{goal.strip() or title}\n"
        f"{ref_block}\n\n"
        f"請直接輸出提示詞正文（不要加解釋文字），可參考此基本框架：\n{skeleton}"
    )


def _draft_via_gemini_web(driver_factory: Any, meta_prompt: str, model: str) -> str:
    """Send `meta_prompt` to the signed-in Gemini Web browser session and read the reply.

    Args:
        driver_factory: Zero-arg callable returning a `GeminiWebDriver` context manager.
        meta_prompt: Complete meta-prompt instructing Gemini to author a module prompt.
        model: Target Gemini Web model name.

    Returns:
        Raw Markdown draft string.
    """
    with driver_factory() as driver:
        driver.open_chapter_chat("AI 幫寫提示詞")
        if model:
            driver.set_model(model)
        reply = driver.send_prompt_and_read(meta_prompt, expected_model=model, timeout_seconds=180)
        return str(reply).strip()


def _draft_result(
    used_ai: bool, mode: str, template: str, meta_prompt: str, warning: str = ""
) -> dict[str, Any]:
    """Shape the `ai_draft_prompt` result.

    Args:
        used_ai: Whether an AI produced the template.
        mode: `ollama`, `gemini_web` or `copy`.
        template: Prompt template to show in the editor.
        meta_prompt: Copyable prompt for writing the template with another AI.
        warning: Optional warning shown to the user.

    Returns:
        Dictionary with `used_ai`, `mode`, `template`, `meta_prompt`, `warning`.
    """
    return {
        "used_ai": used_ai,
        "mode": mode,
        "template": template,
        "meta_prompt": meta_prompt,
        "warning": warning,
    }


def _try_ai_draft(
    mode: str, meta_prompt: str, ollama_client: Any, gemini_driver_factory: Any, model: str
) -> str:
    """Ask the chosen AI for a draft; any failure falls back to an empty draft (logged).

    Args:
        mode: `ollama` or `gemini_web`.
        meta_prompt: Prompt asking the AI to write the step prompt.
        ollama_client: Optional `OllamaClient` with `.generate(prompt)`.
        gemini_driver_factory: Optional factory returning a `GeminiWebDriver` context manager.
        model: Gemini Web model name.

    Returns:
        Draft text, or "" when no AI was available or it failed.
    """
    if mode == "gemini_web" and gemini_driver_factory is not None:
        try:
            return _draft_via_gemini_web(gemini_driver_factory, meta_prompt, model)
        except (OSError, RuntimeError, ValueError, TypeError) as exc:
            logger.warning("Gemini Web AI prompt draft failed (falling back): %s", exc)
            return ""
    if ollama_client is not None:
        try:
            return str(ollama_client.generate(meta_prompt)).strip()
        except (OSError, RuntimeError, ValueError, TypeError) as exc:
            logger.warning("Ollama AI prompt draft failed (falling back to skeleton): %s", exc)
    return ""


def ai_draft_prompt(
    goal: str,
    step_id: str,
    title: str,
    ollama_client: Any = None,
    base_template: str = "",
    mode: str = "ollama",
    gemini_driver_factory: Any = None,
    model: str = "Hydrogen",
) -> dict[str, Any]:
    """Draft or refine a compliant prompt via Ollama, signed-in Gemini Web, or copyable meta-prompt.

    Args:
        goal: User's plain-language goal for the new prompt version.
        step_id: Target step identifier.
        title: Step title.
        ollama_client: Optional `OllamaClient` instance with `.generate(prompt, system_prompt)`.
        base_template: Optional existing template to refine instead of starting from scratch.
        mode: `ollama`, `gemini_web`, or `copy`.
        gemini_driver_factory: Optional factory returning a `GeminiWebDriver` context manager.
        model: Gemini Web model name when `mode == "gemini_web"`.

    Returns:
        Dictionary with `used_ai`, `mode`, `template`, `meta_prompt`, and optional `warning`.
    """
    skeleton = build_custom_step_skeleton(step_id, title, goal)
    meta_prompt = _build_meta_prompt(goal, title, skeleton, base_template)
    if mode == "copy":
        return _draft_result(False, mode, base_template.strip() or skeleton, meta_prompt)
    draft = _try_ai_draft(mode, meta_prompt, ollama_client, gemini_driver_factory, model)
    if draft:
        return _draft_result(True, mode, ensure_required_placeholders(step_id, draft), meta_prompt)
    warning = (
        "無法透過所選 AI 連線產生，已填入標準基本框架；"
        "你也可以複製 meta_prompt 請 Claude / Gemini / ChatGPT 撰寫後貼回。"
    )
    return _draft_result(False, mode, skeleton, meta_prompt, warning)
