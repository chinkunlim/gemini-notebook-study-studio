"""Fenced blocks in NoteStudio notes must render as diagrams or code, not as loose text (Refs: ISSUE-122).

The sample below copies the shape of a real stitched chapter note: YAML front matter, a
```mindmap outline (module 01), a ```mermaid flowchart and a table. Python-Markdown was run
without fenced-code support, so the fences showed up as literal "```mindmap" lines, the outline
became headings and bullet lists, and the flowchart became one long line of source text.
"""

from __future__ import annotations

import html
import re
import unittest

from notebooklm_batch_studio.services.converters.fenced_blocks import ascii_tree_to_tree
from notebooklm_batch_studio.services.converters.report_converter import (
    markdown_fragment,
    outline_to_tree,
    report_to_html,
)

SAMPLE_NOTE = """---
chapter: 02
title: Sample-Chapter
---

# 模組一：【Mindmap 心智圖與章節架構】

```mindmap
# 第2章 研究方法概論 (p.18-41)
- 研究取向分類 (p.19)
  - 實驗與非實驗 (p.19)
    - 實驗研究：操弄自變項 (p.19)
  - 量化與質性 (p.19)
- 變項 <IV> & <DV> (p.20)
```

## 決策流程

```mermaid
flowchart TD
  Start -->|"界定研究性質"| D1
  D1 -->|"是：欲驗因果"| D2
```

| 概念 | 說明 |
|---|---|
| 自變項 | 假定的原因 |
"""


class FencedBlockRenderTest(unittest.TestCase):
    """ISSUE-122: mind map, mermaid and other fences in the note viewer."""

    def setUp(self) -> None:
        """Render the sample note as the note viewer does."""
        self.page = report_to_html("ch02_學習筆記", SAMPLE_NOTE)
        self.visible = re.sub(r"<iframe[^>]*></iframe>", "", self.page)

    def test_no_literal_fence_or_front_matter_text(self) -> None:
        """No "```" fence line or front matter key is shown as text."""
        self.assertNotIn("```", self.visible)
        self.assertNotIn("chapter: 02", self.visible)

    def test_mindmap_block_becomes_an_interactive_mind_map(self) -> None:
        """The ```mindmap block is an embedded interactive mind map plus a text outline."""
        frame = re.search(r'<iframe[^>]*class="note-mindmap"[^>]*srcdoc="([^"]*)"', self.page)
        self.assertIsNotNone(frame)
        doc = html.unescape(frame.group(1) if frame else "")
        self.assertIn('id="svg"', doc)
        self.assertIn('class="standalone"', doc)  # keeps its own toolbar inside the note page
        self.assertIn("研究取向分類", doc)
        self.assertIn("<details", self.page)
        # The outline is not turned into page headings.
        self.assertNotRegex(self.visible, r"<h1>第2章")

    def test_mermaid_block_stays_one_code_block(self) -> None:
        """The ```mermaid source is kept as a labelled code block with its line breaks."""
        block = re.search(r'<pre class="note-diagram-src"[^>]*><code[^>]*>([\s\S]*?)</code></pre>', self.page)
        self.assertIsNotNone(block)
        self.assertIn("\n  Start --&gt;", block.group(1) if block else "")

    def test_text_in_blocks_is_escaped_once(self) -> None:
        """`<` and `&` inside a fenced block are escaped once, never doubly or left raw."""
        # (the iframe srcdoc attribute legitimately holds one more layer of escaping)
        self.assertNotIn("&amp;lt;", self.visible)
        self.assertNotIn("<IV>", self.visible)

    def test_tables_still_render(self) -> None:
        """The table after the fences is still a real table."""
        self.assertIn("<table>", self.page)
        self.assertIn("<td>假定的原因</td>", self.page)

    def test_chat_fragment_uses_a_plain_outline(self) -> None:
        """Tutor / Q&A fragments show a mind map as a nested list, without an iframe."""
        frag = markdown_fragment("```mindmap\n# 根\n- 子一\n  - 孫\n- 子二\n```")
        self.assertNotIn("<iframe", frag)
        self.assertNotIn("```", frag)
        self.assertRegex(frag, r"<li>子一<ul><li>孫</li></ul></li>")


SPLIT_TABLE = """| 維度 | 方法甲 | 方法乙 |
| --- | --- | --- |
| 機制 | 隨機程序讓各組相等

 | 逐一配對相同特徵者
第二行說明

 |
| 限制 | 需要大樣本 | 只控制已知變項 |

之後的段落。
"""


class GeminiOutputQuirksTest(unittest.TestCase):
    """ISSUE-122: patterns seen in real Gemini notes."""

    def test_citation_after_closing_fence_still_closes_the_block(self) -> None:
        """```(p. 1, 3) closes the block; the citation stays as text after it."""
        page = report_to_html("x", "```mermaid\nflowchart TD\n  A --> B\n```(p. 1, 3)\n\n## 下一節\n")
        visible = re.sub(r"<iframe[^>]*></iframe>", "", page)
        self.assertNotIn("```", visible)
        self.assertIn("(p. 1, 3)", visible)
        self.assertIn("<h2>下一節</h2>", visible)

    def test_row_split_across_lines_stays_in_the_table(self) -> None:
        """A row broken by blank lines and in-cell line breaks becomes one table row."""
        frag = markdown_fragment(SPLIT_TABLE)
        self.assertEqual(frag.count("<tr>"), 3)
        self.assertIn("逐一配對相同特徵者<br>第二行說明", frag)
        self.assertNotRegex(frag, r"<p>\s*\|")
        self.assertIn("<p>之後的段落。</p>", frag)

    def test_markdown_wrapper_with_nested_fences_is_unwrapped(self) -> None:
        """A module wrapped in ```markdown, with ```text and ```flowchart inside, renders normally."""
        note = (
            "```markdown\n# 模組一\n\n```text\n第7章\n├── 1. 導論\n```\n\n### 架構圖\n\n"
            "```flowchart\nflowchart LR\n  A --> B\n```\n\n```\n\n```\n```\n"
        )
        page = report_to_html("x", note)
        visible = re.sub(r"<iframe[^>]*></iframe>", "", page)
        self.assertNotIn("```", visible)
        self.assertIn("<h1>模組一</h1>", visible)
        self.assertIn("<h3>架構圖</h3>", visible)
        self.assertIn("├── 1. 導論", visible)
        self.assertIn('class="note-diagram-src"', visible)

    def test_valid_rows_without_trailing_pipe_are_not_merged(self) -> None:
        """Rows that omit the trailing pipe (valid Markdown) stay separate rows."""
        frag = markdown_fragment("| a | b |\n| --- | --- |\n| 1 | 2\n| 3 | 4\n")
        self.assertEqual(frag.count("<tr>"), 3)


class AsciiTreeTest(unittest.TestCase):
    """ISSUE-122: the older module 01 format (```text ASCII tree) is a mind map too."""

    TREE = (
        "第7章 職場與家庭\n├── 1. 導論\n│   ├── 1.1 界線模糊\n│   └── 1.2 平衡\n"
        "└── 2. 變遷\n    └── 2.1 人口統計"
    )

    def test_ascii_tree_block_becomes_a_mind_map(self) -> None:
        """A ```text block drawn with ├── / └── renders as an interactive mind map."""
        page = report_to_html("x", f"```text\n{self.TREE}\n```\n")
        self.assertIn('class="note-mindmap"', page)
        tree = ascii_tree_to_tree(self.TREE)
        self.assertIsNotNone(tree)
        assert tree is not None
        self.assertEqual(tree["title"], "第7章 職場與家庭")
        self.assertEqual([c["title"] for c in tree["children"]], ["1. 導論", "2. 變遷"])
        self.assertEqual([c["title"] for c in tree["children"][0]["children"]], ["1.1 界線模糊", "1.2 平衡"])
        self.assertEqual(tree["children"][1]["children"][0]["title"], "2.1 人口統計")

    def test_plain_text_block_stays_code(self) -> None:
        """A ```text block without tree branches stays a code block."""
        page = report_to_html("x", "```text\n第一行\n第二行\n```\n")
        self.assertNotIn('class="note-mindmap"', page)
        self.assertIn("<pre><code", page)


class OutlineToTreeTest(unittest.TestCase):
    """ISSUE-122: the markmap-style outline becomes the {title, children} tree."""

    def test_heading_root_and_two_space_nesting(self) -> None:
        """`# root` plus `- ` items indented by two spaces build the tree."""
        tree = outline_to_tree("# 根\n- 子一\n  - 孫\n- 子二", fallback_title="心智圖")
        self.assertEqual(tree["title"], "根")
        self.assertEqual([c["title"] for c in tree["children"]], ["子一", "子二"])
        self.assertEqual(tree["children"][0]["children"][0]["title"], "孫")

    def test_no_heading_uses_fallback_and_tabs_or_four_spaces(self) -> None:
        """Without a heading the fallback title is the root; tabs and 4 spaces also nest."""
        tree = outline_to_tree("- A\n\t- B\n- C\n    - D", fallback_title="心智圖")
        self.assertEqual(tree["title"], "心智圖")
        self.assertEqual(tree["children"][0]["children"][0]["title"], "B")
        self.assertEqual(tree["children"][1]["children"][0]["title"], "D")


if __name__ == "__main__":
    unittest.main()
