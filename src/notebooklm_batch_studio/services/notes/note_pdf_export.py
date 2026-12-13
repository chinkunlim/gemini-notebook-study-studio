"""Deterministic Markdown-to-HTML/PDF converter for Note Studio chapters (SPEC-043).

Enforces:
- Hanging indent for bullet/numbered lists (second line aligns with first character after bullet).
- Justified body text (`text-align: justify`).
- Uniform-size LaTeX fractions (`\\frac` normalized to `\\dfrac` and rendered with 1em num/den).
"""

from __future__ import annotations

import html
import logging
import re
from pathlib import Path
from typing import Protocol

import markdown

logger = logging.getLogger(__name__)

_YAML_FRONTMATTER = re.compile(r"^---\s*\n[\s\S]*?\n---\s*\n", re.MULTILINE)
_BLOCK_PATTERN = re.compile(r"^:::(QEC|康乃爾|題目)([^\n]*)\n([\s\S]*?)^:::\s*$", re.MULTILINE)
_FRAC_PATTERN = re.compile(r"\\(?:d|t|c)?frac\{([^{}]+)\}\{([^{}]+)\}")
_DISPLAY_MATH = re.compile(r"\$\$([\s\S]+?)\$\$")
_INLINE_MATH = re.compile(r"(?<!\$)\$(?!\$)([^\n$]+?)(?<!\$)\$(?!\$)")

_PDF_CSS = """
@page { size: A4; margin: 16mm 16mm 18mm 16mm; }
body {
  font-family: "Noto Sans TC", "PingFang TC", "Microsoft JhengHei", sans-serif;
  font-size: 10.5pt;
  line-height: 1.65;
  color: #1f2328;
  text-align: justify;
  text-justify: inter-ideograph;
}
h1 { font-size: 16pt; margin: 0 0 10px; border-bottom: 2px solid #1f6feb; padding-bottom: 4px; }
h2 { font-size: 13pt; margin: 16px 0 6px; color: #0969da; page-break-after: avoid; }
h3 { font-size: 11.5pt; margin: 12px 0 4px; page-break-after: avoid; }
p { margin: 0.45em 0; text-align: justify; text-justify: inter-ideograph; }
ul, ol {
  margin: 0.3em 0;
  padding-left: 1.45em;
  list-style-position: outside;
}
li {
  margin: 0.2em 0;
  text-align: justify;
  text-justify: inter-ideograph;
  padding-left: 0.15em;
}
.note-block {
  border: 1px solid #d0d7de;
  border-left: 4px solid #1f6feb;
  border-radius: 6px;
  padding: 10px 14px;
  margin: 10px 0;
  background: #f6f8fa;
  break-inside: avoid;
}
.note-block-title { font-weight: 700; color: #0969da; margin-bottom: 6px; }
.math-display {
  display: block;
  text-align: center;
  margin: 8px 0;
  font-family: "Cambria Math", "STIX Two Math", "Times New Roman", serif;
  font-size: 1em;
}
.math-inline {
  font-family: "Cambria Math", "STIX Two Math", "Times New Roman", serif;
  font-size: 1em;
}
.math-frac {
  display: inline-flex;
  flex-direction: column;
  align-items: center;
  vertical-align: middle;
  margin: 0 2px;
  line-height: 1.15;
  font-size: 1em;
}
.math-frac .num { border-bottom: 1px solid currentColor; padding: 0 3px 1px; font-size: 1em; }
.math-frac .den { padding: 1px 3px 0; font-size: 1em; }
table { width: 100%; border-collapse: collapse; margin: 10px 0; font-size: 9.5pt; }
th, td { border: 1px solid #d0d7de; padding: 6px 8px; text-align: left; }
th { background: #eaeef2; }
pre, code { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 9pt; }
pre {
  background: #f6f8fa;
  padding: 10px;
  border-radius: 6px;
  overflow-x: auto;
  max-width: 100%;
  box-sizing: border-box;
  white-space: pre-wrap;
  word-break: break-word;
}
svg { max-width: 100%; height: auto; }
""".strip()


class HtmlToPdfProtocol(Protocol):
    """Port for rendering an HTML document string to a PDF file."""

    def render_pdf(self, html_content: str, output_pdf: Path) -> None:
        """Render `html_content` to `output_pdf`.

        Args:
            html_content: Complete HTML5 document string.
            output_pdf: Destination PDF file path.
        """


def normalize_latex_fractions(text: str) -> str:
    """Normalize `\\frac{...}{...}` to `\\dfrac{...}{...}` so numerators/denominators stay full-size.

    Args:
        text: Markdown or LaTeX source text.

    Returns:
        Text with `\\frac` replaced by `\\dfrac`.
    """
    return re.sub(r"(?<![a-zA-Z])\\frac\{", r"\\dfrac{", text)


def _render_math_expr(expr: str) -> str:
    """Render a LaTeX expression to HTML with uniform-size fractions.

    Args:
        expr: Inner LaTeX math string.

    Returns:
        Safe HTML span/fraction markup.
    """
    escaped = html.escape(normalize_latex_fractions(expr.strip()))
    return _FRAC_PATTERN.sub(
        r'<span class="math-frac"><span class="num">\1</span><span class="den">\2</span></span>',
        escaped,
    )


def _preprocess_blocks(md_text: str) -> str:
    """Convert `:::QEC`, `:::康乃爾`, and `:::題目` blocks into styled HTML containers.

    Args:
        md_text: Markdown content without YAML frontmatter.

    Returns:
        Preprocessed Markdown with HTML container blocks.
    """

    def _replace(match: re.Match[str]) -> str:
        """Wrap one `:::` block match into a styled HTML container.

        Args:
            match: Regex match object.

        Returns:
            Styled HTML div string.
        """
        kind = match.group(1)
        meta = html.escape(match.group(2).strip())
        inner = markdown.markdown(match.group(3).strip(), extensions=["tables", "fenced_code"])
        header = f"{kind} {meta}".strip()
        return f'<div class="note-block"><div class="note-block-title">{header}</div>{inner}</div>'

    return _BLOCK_PATTERN.sub(_replace, md_text)


def build_note_pdf_html(markdown_text: str, title: str = "學習筆記") -> str:
    """Convert a Note Studio chapter Markdown file into deterministic print-ready HTML.

    Args:
        markdown_text: Raw `.md` content.
        title: Document `<title>` value.

    Returns:
        Complete HTML5 document string ready for headless PDF rendering.
    """
    body = _YAML_FRONTMATTER.sub("", markdown_text.strip(), count=1)
    body = normalize_latex_fractions(body)
    body = _DISPLAY_MATH.sub(
        lambda m: f'<div class="math-display">{_render_math_expr(m.group(1))}</div>',
        body,
    )
    body = _INLINE_MATH.sub(
        lambda m: f'<span class="math-inline">{_render_math_expr(m.group(1))}</span>',
        body,
    )
    body = _preprocess_blocks(body)
    rendered_html = markdown.markdown(body, extensions=["tables", "fenced_code", "sane_lists"])
    safe_title = html.escape(title)
    return (
        f"<!doctype html><html lang='zh-Hant'><head><meta charset='utf-8'>"
        f"<title>{safe_title}</title><style>{_PDF_CSS}</style></head>"
        f"<body>{rendered_html}</body></html>"
    )


def export_note_markdown_to_pdf(
    md_path: Path,
    pdf_renderer: HtmlToPdfProtocol,
    output_pdf: Path | None = None,
) -> Path:
    """Render a Note Studio `.md` file to a `.pdf` file next to it.

    Args:
        md_path: Path to the source `.md` file.
        pdf_renderer: Adapter implementing `render_pdf(html_content, output_pdf)`.
        output_pdf: Optional explicit PDF output path (defaults to `md_path.with_suffix('.pdf')`).

    Returns:
        Path to the generated `.pdf` file.

    Raises:
        FileNotFoundError: If `md_path` does not exist.
    """
    if not md_path.is_file():
        raise FileNotFoundError(f"找不到筆記檔案：{md_path}")
    target = output_pdf or md_path.with_suffix(".pdf")
    target.parent.mkdir(parents=True, exist_ok=True)
    html_doc = build_note_pdf_html(md_path.read_text(encoding="utf-8"), title=md_path.stem)
    pdf_renderer.render_pdf(html_doc, target)
    logger.info("Exported Note Studio PDF: %s -> %s", md_path.name, target)
    return target
