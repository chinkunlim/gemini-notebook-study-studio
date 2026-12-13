"""SPEC-043: Note Studio unified tags, custom prompt versions, UI controls, and deterministic PDF export."""

from __future__ import annotations

import logging
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.entrypoints.api import create_app
from notebooklm_batch_studio.services.notes.custom_prompt_ai import ai_draft_prompt
from notebooklm_batch_studio.services.notes.custom_prompts import (
    activate_prompt_version,
    create_custom_step,
    get_prompt_editor_state,
    reset_custom_prompt,
    save_custom_prompt,
)
from notebooklm_batch_studio.services.notes.module_prompts import StepPromptContext, load_module_prompt
from notebooklm_batch_studio.services.notes.note_pdf_export import (
    build_note_pdf_html,
    export_note_markdown_to_pdf,
)
from notebooklm_batch_studio.services.notes.note_pipeline_service import (
    ChapterNoteRequest,
    NotePipelineService,
)
from notebooklm_batch_studio.services.notes.step_validator import validate_step_output

logger = logging.getLogger(__name__)

INDEX_HTML = (
    Path(__file__).resolve().parents[1]
    / "src"
    / "notebooklm_batch_studio"
    / "entrypoints"
    / "static"
    / "index.html"
)


class _FakePdfRenderer:
    """Offline fake HtmlToPdfProtocol recording rendered HTML and writing a minimal PDF header."""

    def __init__(self) -> None:
        self.last_html: str = ""

    def render_pdf(self, html_content: str, output_pdf: Path) -> None:
        """Store HTML and write a minimal valid PDF byte header.

        Args:
            html_content: Rendered HTML string.
            output_pdf: Target PDF path.
        """
        self.last_html = html_content
        output_pdf.write_bytes(b"%PDF-1.4\n%fake\n")


class NoteStudioSpec043Test(unittest.TestCase):
    """Verify SPEC-043 S1-S4 end-to-end offline."""

    def test_s1_unified_end_markers_and_five_level_depth_warning(self) -> None:
        """@spec SPEC-043 S1: accepts ===END===/[END_OF_NOTE]/<!-- END -->, strips them, warns >5 levels."""
        for marker in ("===END===", "[END_OF_NOTE]", "<!-- END -->"):
            res = validate_step_output(f"- L1\n  - L2\n{marker}")
            self.assertTrue(res.is_valid, msg=marker)
            self.assertEqual(res.clean_markdown, "- L1\n  - L2")
            self.assertEqual(res.warnings, [])

        deep = "- L1\n  - L2\n    - L3\n      - L4\n        - L5\n          - L6\n===END==="
        res_deep = validate_step_output(deep)
        self.assertTrue(res_deep.is_valid)
        self.assertTrue(any("5 層" in w for w in res_deep.warnings))

        rendered = load_module_prompt("01_mindmap", StepPromptContext("心理學", "ch01", "導論"))
        self.assertIn("[END_OF_NOTE]", rendered)
        self.assertIn("\\dfrac", rendered)
        self.assertIn("5 層", rendered)

    def test_s2_custom_prompt_override_and_reset_keep_bundled_intact(self) -> None:
        """@spec SPEC-043 S2: custom prompts save to DATA_DIR, apply on load, and reset cleanly."""
        with tempfile.TemporaryDirectory() as tmp:
            override_dir = Path(tmp) / "prompts" / "custom"
            init = get_prompt_editor_state("01_mindmap", override_dir=override_dir)
            self.assertFalse(init["is_custom"])

            saved = save_custom_prompt(
                "01_mindmap",
                "請為 {{COURSE_NAME}} {{CHAPTER_ID}} 產生自訂心智圖。",
                override_dir=override_dir,
            )
            self.assertTrue(saved["is_custom"])
            loaded = load_module_prompt(
                "01_mindmap",
                StepPromptContext("社會心理學", "ch01", "導論"),
                override_dir=override_dir,
            )
            self.assertIn("社會心理學 ch01 產生自訂心智圖", loaded)
            self.assertIn("[END_OF_NOTE]", loaded)

            reset = reset_custom_prompt("01_mindmap", override_dir=override_dir)
            self.assertFalse(reset["is_custom"])

    def test_s3_deterministic_pdf_html_has_justify_hanging_indent_and_dfrac(self) -> None:
        """@spec SPEC-043 S3: PDF HTML enforces justified text, hanging indent, and uniform-size fractions."""
        md = (
            "---\nid: ch01\n---\n# 第一章\n\n"
            "- 第一層要點\n  - 第二層要點\n\n"
            "公式：$\\frac{a+b}{c+d}$ 與 $$\\frac{X}{Y}$$\n\n"
            ":::QEC 歸因偏誤\nQ: 什麼是基本歸因謬誤？\nE: 實驗證據...\nC: 結論...\n:::\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            md_path = Path(tmp) / "ch01.md"
            md_path.write_text(md, encoding="utf-8")
            renderer = _FakePdfRenderer()
            pdf_path = export_note_markdown_to_pdf(md_path, renderer)
            self.assertTrue(pdf_path.is_file())
            html_out = build_note_pdf_html(md, title="ch01")
            self.assertIn("text-align: justify", html_out)
            self.assertIn("list-style-position: outside", html_out)
            expected_frac = (
                '<span class="math-frac"><span class="num">a+b</span><span class="den">c+d</span></span>'
            )
            self.assertIn(expected_frac, html_out)
            self.assertIn("font-size: 1em", html_out)
            self.assertIn("note-block", html_out)

    def test_s4_http_custom_prompt_routes_and_ui_controls(self) -> None:
        """@spec SPEC-043 S4: HTTP custom prompt API and UI model select / notebook picker exist."""
        html_src = INDEX_HTML.read_text(encoding="utf-8")
        self.assertIn('<select id="ngModel"', html_src)
        self.assertIn('id="ngNotebookSelect"', html_src)
        self.assertIn('id="ngAdvancedBox"', html_src)
        self.assertIn("exportCurrentNotePdf()", html_src)

        with tempfile.TemporaryDirectory() as tmp:
            cfg = AppConfig(data_dir=Path(tmp) / "data", log_to_file=False)
            cfg.ensure_data_dirs()
            client = TestClient(create_app(cfg), base_url="http://127.0.0.1")
            r_get = client.get("/api/notes/prompts/editor/01_mindmap")
            self.assertEqual(r_get.status_code, 200)
            self.assertFalse(r_get.json()["is_custom"])

            r_put = client.put(
                "/api/notes/prompts/custom/01_mindmap",
                json={"template": "自訂提示詞 {{COURSE_NAME}}"},
            )
            self.assertEqual(r_put.status_code, 200)
            self.assertTrue(r_put.json()["is_custom"])

            r_del = client.delete("/api/notes/prompts/custom/01_mindmap")
            self.assertEqual(r_del.status_code, 200)
            self.assertFalse(r_del.json()["is_custom"])

    def test_s5_chat_title_format_and_markmap_elk_prompt(self) -> None:
        """Chat title uses `[course ChNN] title` and 01_mindmap uses markmap + ELK."""
        req = ChapterNoteRequest(
            course_key="115-1_CP30210",
            course_name="心理學研究法",
            chapter_id="ch01",
            chapter_title="Introduction-to-Scientific-Research",
        )
        self.assertEqual(
            NotePipelineService._format_chat_title(req),
            "[心理學研究法 Ch01] Introduction-to-Scientific-Research",
        )
        rendered = load_module_prompt("01_mindmap", StepPromptContext("心理學研究法", "ch01", "導論"))
        self.assertIn("Markmap", rendered)
        self.assertIn("'defaultRenderer': 'elk'", rendered)

    def test_s6_multi_version_custom_steps_and_ai_draft(self) -> None:
        """Multi-version prompt switching, custom steps (09+), and AI drafting preserve placeholders."""
        with tempfile.TemporaryDirectory() as tmp:
            override_dir = Path(tmp) / "prompts" / "custom"
            s1 = save_custom_prompt("01_mindmap", "版本A內容", override_dir, version_name="考前版")
            s2 = save_custom_prompt("01_mindmap", "版本B內容", override_dir, version_name="深度版")
            self.assertEqual(set(s2["versions"]), {"考前版", "深度版"})
            self.assertEqual(s2["active_version"], "深度版")
            self.assertIn("{{COURSE_NAME}}", s1["template"])

            sw = activate_prompt_version("01_mindmap", "考前版", override_dir)
            self.assertEqual(sw["active_version"], "考前版")
            self.assertIn("版本A內容", sw["template"])

            step9 = create_custom_step("09_clinical", "臨床案例", "", override_dir)
            self.assertTrue(step9["is_custom_step"])
            self.assertIn("{{COURSE_NAME}}", step9["template"])
            self.assertIn("\\dfrac", step9["template"])

            draft = ai_draft_prompt("強調考點比較", "09_clinical", "臨床案例", ollama_client=None)
            self.assertFalse(draft["used_ai"])
            self.assertIn("{{COURSE_NAME}}", draft["template"])
            self.assertIn("強調考點比較", draft["meta_prompt"])

            copy_draft = ai_draft_prompt("考點整理", "09_clinical", "臨床案例", mode="copy")
            self.assertEqual(copy_draft["mode"], "copy")
            self.assertIn("{{COURSE_NAME}}", copy_draft["meta_prompt"])

            class _FakeChatCtx:
                def __enter__(self):
                    return self

                def __exit__(self, *args):
                    return False

                def open_chapter_chat(self, title: str = "") -> None:
                    self.title = title

                def set_model(self, m: str) -> None:
                    self.model = m

                def send_prompt_and_read(self, p: str, **kwargs) -> str:
                    return "# 模組：【臨床案例】\n- 測試內容"

            gem_draft = ai_draft_prompt(
                "臨床案例",
                "09_clinical",
                "臨床案例",
                mode="gemini_web",
                gemini_driver_factory=lambda: _FakeChatCtx(),
            )
            self.assertTrue(gem_draft["used_ai"])
            self.assertIn("{{COURSE_NAME}}", gem_draft["template"])
