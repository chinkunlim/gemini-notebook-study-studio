"""Render fenced blocks of note Markdown (```mindmap, ```mermaid, other code) before Markdown runs.

Python-Markdown is used without its fenced-code extension, and the report text is HTML-escaped
before rendering, so fences used to show up as literal text (Refs: ISSUE-122). Each fence is
replaced by a placeholder line, rendered here from the raw text (escaped exactly once), and put
back after Markdown rendering:

- ```mindmap (markmap-style outline, NoteStudio module 01) and ```text ASCII trees (├── / └──,
  the older module 01 prompt): an interactive offline mind map in an iframe (full pages) or a
  nested list (chat fragments), plus the text outline.
- ```mermaid: a labelled code block that keeps its line breaks (no diagram library is bundled).
- any other language: a normal code block.
"""

from __future__ import annotations

import html
import logging
import re
from typing import Any

from notebooklm_batch_studio.services.converters.mindmap_converter import mindmap_to_html

logger = logging.getLogger(__name__)

# One fence line: ``` or ~~~, then an optional language, or (on a closing fence) a page citation
# Gemini sometimes writes right after it (```(p. 1, 3)); that text is kept after the block.
_FENCE_LINE = re.compile(r"^[ \t]{0,3}(?P<fence>`{3,}|~{3,})[ \t]*(?P<lang>[\w+-]*)[ \t]*(?P<trail>[^\n]*)$")
# Languages whose block is really note Markdown wrapped in a fence (unwrapped and rendered).
_MARKDOWN_LANGS = {"markdown", "md"}
# Languages that hold a Mermaid diagram.
_MERMAID_LANGS = {"mermaid", "flowchart", "graph"}
# YAML front matter at the very start of a note.
_FRONT_MATTER = re.compile(r"\A---[ \t]*\n(?:[\w\- ]+:[^\n]*\n){1,20}---[ \t]*\n")
_ITEM = re.compile(r"^(?P<indent>[ \t]*)[-*+][ \t]+(?P<text>.+?)\s*$")
_HEADING = re.compile(r"^#{1,6}[ \t]+(?P<text>.+?)\s*$")
_PLACEHOLDER = "@@NBS_BLOCK_{}@@"
# One branch of an ASCII tree (older NoteStudio prompt: ```text with ├── / └──).
_ASCII_BRANCH = re.compile(r"(├──|└──|\|--|`--)\s*")


def strip_front_matter(text: str) -> str:
    """Drop YAML front matter (`---` key lines `---`) at the start of a note.

    Args:
        text: Note Markdown.

    Returns:
        Markdown without the front matter block.
    """
    return _FRONT_MATTER.sub("", text, count=1)


def _indent_width(indent: str) -> int:
    """Width of a list indent, counting a tab as four spaces.

    Args:
        indent: Leading whitespace of an outline line.

    Returns:
        Indent width in spaces.
    """
    return len(indent.replace("\t", "    "))


def outline_to_tree(outline: str, fallback_title: str) -> dict[str, Any]:
    """Turn a markmap-style outline (`# root`, nested `- ` items) into a `{title, children}` tree.

    Args:
        outline: Body of a ```mindmap block.
        fallback_title: Root title when the outline has no heading line.

    Returns:
        Nested dictionary accepted by `mindmap_to_html`.
    """
    root: dict[str, Any] = {"title": fallback_title, "children": []}
    stack: list[tuple[int, dict[str, Any]]] = [(-1, root)]
    for line in outline.splitlines():
        heading = _HEADING.match(line)
        if heading and not root["children"] and root["title"] == fallback_title:
            root["title"] = heading.group("text")
            continue
        item = _ITEM.match(line)
        if not item:
            continue
        width = _indent_width(item.group("indent"))
        node: dict[str, Any] = {"title": item.group("text"), "children": []}
        while stack[-1][0] >= width:
            stack.pop()
        stack[-1][1]["children"].append(node)
        stack.append((width, node))
    return root


def ascii_tree_to_tree(body: str) -> dict[str, Any] | None:
    """Turn an ASCII tree (`├── `, `│   `, `└── `) into a `{title, children}` tree.

    Args:
        body: Text of a ```text block.

    Returns:
        The tree, or None when the text is not an ASCII tree (fewer than three branches).
    """
    lines = [ln for ln in body.splitlines() if ln.strip()]
    branches = [(ln, _ASCII_BRANCH.search(ln)) for ln in lines]
    if not lines or sum(1 for _, m in branches if m) < 3 or branches[0][1]:
        return None
    root: dict[str, Any] = {"title": lines[0].strip(), "children": []}
    stack: list[tuple[int, dict[str, Any]]] = [(-1, root)]
    for line, match in branches[1:]:
        if not match:
            if len(stack) > 1:  # a wrapped continuation of the previous node
                stack[-1][1]["title"] += " " + line.strip().lstrip("│|").strip()
            continue
        depth = match.start()
        node: dict[str, Any] = {"title": line[match.end() :].strip(), "children": []}
        while stack[-1][0] >= depth:
            stack.pop()
        stack[-1][1]["children"].append(node)
        stack.append((depth, node))
    return root


def _tree_to_list(node: dict[str, Any]) -> str:
    """Render tree children as nested `<ul>` lists (escaped text).

    Args:
        node: Tree node with `children`.

    Returns:
        HTML list, or "" when the node has no children.
    """
    if not node["children"]:
        return ""
    items = "".join(f"<li>{html.escape(c['title'])}{_tree_to_list(c)}</li>" for c in node["children"])
    return f"<ul>{items}</ul>"


def _render_mindmap(body: str, interactive: bool, tree: dict[str, Any] | None = None) -> str:
    """Render one ```mindmap block (or an ASCII tree already parsed into `tree`).

    Args:
        body: Outline text inside the fence.
        interactive: True for a full page (iframe mind map + collapsible outline), False for a list.
        tree: Pre-built tree (ASCII tree blocks); None parses `body` as a markmap outline.

    Returns:
        HTML for the block.
    """
    tree = tree or outline_to_tree(body, fallback_title="心智圖")
    outline_html = f"<p><strong>{html.escape(tree['title'])}</strong></p>{_tree_to_list(tree)}"
    if not interactive:
        return f'<div class="note-mindmap-outline">{outline_html}</div>'
    # "standalone": keep the mind map's own toolbar, there is no outer control panel here.
    doc = mindmap_to_html(tree["title"], tree).replace(
        '<html lang="zh-Hant">', '<html lang="zh-Hant" class="standalone">', 1
    )
    return (
        f'<iframe class="note-mindmap" title="{html.escape(tree["title"])}" '
        f'srcdoc="{html.escape(doc, quote=True)}"></iframe>'
        f'<details class="note-mindmap-outline"><summary>大綱文字</summary>{outline_html}</details>'
    )


def _render_block(lang: str, body: str, interactive: bool) -> str:
    """Render one fenced block by language.

    Args:
        lang: Fence language (lower-case), may be empty.
        body: Raw text inside the fence.
        interactive: Whether mind maps may be interactive (full page).

    Returns:
        HTML for the block.
    """
    if lang == "mindmap":
        return _render_mindmap(body, interactive)
    ascii_tree = ascii_tree_to_tree(body) if lang in ("text", "") else None
    if ascii_tree is not None:
        return _render_mindmap(body, interactive, ascii_tree)
    code = html.escape(body.rstrip("\n"))
    if lang in _MERMAID_LANGS:
        return (
            '<p class="note-diagram-label">流程圖（Mermaid 原始碼，可貼到 Obsidian 或 mermaid.live 檢視）</p>'
            f'<pre class="note-diagram-src"><code class="language-mermaid">{code}</code></pre>'
        )
    cls = f' class="language-{html.escape(lang)}"' if lang else ""
    return f"<pre><code{cls}>{code}</code></pre>"


def _fence_spans(lines: list[str]) -> list[tuple[int, int, str, str]]:
    """Pair opening and closing fences with a stack, so nested fences close in the right order.

    A fence line with a language opens a block (also inside another block); a bare fence closes
    the innermost open block, or opens a block when none is open. An unclosed block runs to the end.

    Args:
        lines: Note lines.

    Returns:
        Top-level blocks as `(start_line, end_line, lang, trail)`; `end_line` is the closing fence
        (or `len(lines)` when unclosed) and `trail` the text after the closing fence.
    """
    spans: list[tuple[int, int, str, str]] = []
    stack: list[tuple[int, str]] = []
    for idx, line in enumerate(lines):
        m = _FENCE_LINE.match(line)
        if not m:
            continue
        lang = m.group("lang").lower()
        if lang or not stack:
            stack.append((idx, lang))
            continue
        start, top_lang = stack.pop()
        if not stack:
            spans.append((start, idx, top_lang, m.group("trail").strip()))
    if stack:
        start, top_lang = stack[0]
        spans.append((start, len(lines), top_lang, ""))
    return spans


def extract_fenced_blocks(text: str, interactive: bool) -> tuple[str, list[str]]:
    """Replace every fenced block with a placeholder line and render the block.

    A ```markdown wrapper (Gemini sometimes wraps a whole module in one) is removed and its
    content handled as ordinary note Markdown, including the fences inside it.

    Args:
        text: Raw (not yet escaped) Markdown.
        interactive: Whether mind maps may be interactive (full page).

    Returns:
        `(text_with_placeholders, rendered_blocks)`.
    """
    rendered: list[str] = []
    out = _extract_into(text, interactive, rendered)
    if rendered:
        logger.debug("Rendered %d fenced block(s) outside Markdown", len(rendered))
    return out, rendered


def _extract_into(text: str, interactive: bool, rendered: list[str]) -> str:
    """Do the work of `extract_fenced_blocks`, appending to a shared block list.

    Args:
        text: Raw Markdown.
        interactive: Whether mind maps may be interactive (full page).
        rendered: Rendered blocks so far; new blocks are appended.

    Returns:
        Text with placeholders.
    """
    lines = text.split("\n")
    parts: list[str] = []
    pos = 0
    for start, end, lang, trail in _fence_spans(lines):
        parts.append("\n".join(lines[pos:start]))
        body = "\n".join(lines[start + 1 : end])
        if lang in _MARKDOWN_LANGS:
            parts.append(_extract_into(body, interactive, rendered))
        elif body.strip():
            rendered.append(_render_block(lang, body, interactive))
            parts.append("\n" + _PLACEHOLDER.format(len(rendered) - 1) + "\n")
        if trail:
            parts.append(trail)
        pos = end + 1
    parts.append("\n".join(lines[pos:]))
    return "\n\n".join(parts) if len(parts) > 1 else parts[0]


def restore_fenced_blocks(rendered_html: str, blocks: list[str]) -> str:
    """Put rendered blocks back in place of their placeholders.

    Args:
        rendered_html: HTML from Python-Markdown.
        blocks: Blocks returned by `extract_fenced_blocks`.

    Returns:
        HTML with the blocks in place.
    """
    for idx, block in enumerate(blocks):
        token = _PLACEHOLDER.format(idx)
        rendered_html = rendered_html.replace(f"<p>{token}</p>", block).replace(token, block)
    return rendered_html
