"""Re-join Markdown table rows that Gemini split across several lines (Refs: ISSUE-122).

Gemini sometimes puts line breaks and blank lines inside table cells, so one row becomes
`| first | cell text` + blank line + ` | next cell` + ... + ` |`. Python-Markdown then stops the
table at the first broken row and shows the rest as loose text with pipes. After a table header
and its `---` separator, lines are gathered (blank lines skipped) until the row has as many pipes
as the header; a line that does not start with `|` continues the previous cell and is joined with
a line-break placeholder that becomes `<br>` after rendering. A pipe line right after an
incomplete row (no blank line between) is a new row: valid Markdown may omit the trailing pipe.
"""

from __future__ import annotations

import logging
import re

logger = logging.getLogger(__name__)

LINE_BREAK = "@@NBS_BR@@"
_SEPARATOR = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$")


def _is_row_start(line: str) -> bool:
    """Tell whether a line starts a table row or a cell.

    Args:
        line: Source line.

    Returns:
        True when the stripped line begins with `|`.
    """
    return line.lstrip().startswith("|")


def _gather_row(lines: list[str], start: int, pipes: int) -> tuple[str, int]:
    """Join the lines of one table row until it has `pipes` pipe characters.

    Args:
        lines: All source lines.
        start: Index of the row's first line.
        pipes: Pipe count of a complete row (from the header).

    Returns:
        `(joined_row, index_after_row)`.
    """
    row = lines[start].strip()
    i = end = start + 1
    saw_blank = False
    while row.count("|") < pipes and i < len(lines):
        nxt = lines[i].strip()
        if not nxt:
            saw_blank, i = True, i + 1
            continue
        if nxt.startswith("|") == (not saw_blank):
            break  # a new row (no blank line before it), or ordinary text after the table
        row = f"{row} {nxt}" if nxt.startswith("|") else f"{row}{LINE_BREAK}{nxt}"
        saw_blank, i = False, i + 1
        end = i
    return row, end


def repair_split_table_rows(text: str) -> str:
    """Re-join table rows broken across lines so every row stays inside its table.

    Args:
        text: Markdown (fenced blocks already removed).

    Returns:
        Markdown whose table rows each fit on one line.
    """
    lines = text.split("\n")
    out: list[str] = []
    i = 0
    repaired = 0
    while i < len(lines):
        line = lines[i]
        if _is_row_start(line) and i + 1 < len(lines) and _SEPARATOR.match(lines[i + 1]):
            pipes = line.strip().count("|")
            out += [line, lines[i + 1]]
            i += 2
            while i < len(lines) and _is_row_start(lines[i]):
                row, after = _gather_row(lines, i, pipes)
                repaired += after - i - 1 > 0
                out.append(row)
                i = after
            continue
        out.append(line)
        i += 1
    if repaired:
        logger.info("Re-joined %d table row(s) split across lines", repaired)
    return "\n".join(out)
