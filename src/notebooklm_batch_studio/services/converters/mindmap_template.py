"""HTML/CSS/JS template constants for standalone interactive mind map rendering."""

from __future__ import annotations

from pathlib import Path

_MINDMAP_HTML_CSS = """
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    height: 100%; overflow: hidden; background: #faf8f4; color: #1f2421;
    font-family: -apple-system, BlinkMacSystemFont, "PingFang TC", "Noto Sans TC", sans-serif;
  }
  .bar {
    display: flex; align-items: center; justify-content: space-between;
    gap: 10px; padding: 10px 14px; background: #ffffff; border-bottom: 1px solid #e7e2d8;
  }
  .bar-title {
    font-size: 13px; font-weight: 600; color: #4b5550;
    overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  }
  .tools { display: flex; align-items: center; gap: 6px; flex: none; }
  .btn {
    border: 1px solid #dfd9ce; background: #faf8f4; color: #1f2421;
    border-radius: 999px; padding: 5px 11px; font-size: 12px; cursor: pointer; font-weight: 500;
  }
  .btn:hover { border-color: #1b4d3e; color: #1b4d3e; }
  .btn.on { background: #1b4d3e; color: #ffffff; border-color: #1b4d3e; }
  .stage {
    position: relative; width: 100%; height: calc(100% - 45px); overflow: hidden; cursor: grab;
    touch-action: none;
    background-image: radial-gradient(#e4dfd5 1px, transparent 1px); background-size: 20px 20px;
  }
  .stage:active { cursor: grabbing; }
  html.theme-dark, html.theme-dark body { background: #0f172a; color: #e2e8f0; }
  html.theme-dark .outline { background: #0f172a; color: #e2e8f0; }
  html.theme-dark .outline h1 { color: #38bdf8; }
  svg { width: 100%; height: 100%; display: block; }
  .node { cursor: pointer; }
  .node rect { transition: filter .15s ease; }
  .node:hover rect { filter: brightness(0.97); }
  .outline {
    display: none; height: calc(100% - 45px); overflow-y: auto;
    padding: 24px 28px; background: #ffffff; line-height: 1.7;
  }
  html.embedded .bar { display: none; }
  html.embedded .stage, html.embedded .outline { height: 100%; }
  .outline.on { display: block; }
  .stage.off { display: none; }
  .outline ul { padding-left: 22px; margin: 4px 0; }
  .outline li { margin: 4px 0; }
  .outline h1 { font-size: 20px; margin-bottom: 12px; color: #1b4d3e; }
"""

# The viewer script lives in real .js files so it is read, documented and checked as JavaScript
# (SPEC-030 R8): layout first, then the viewer that declares the data and starts drawing.
_VIEWER_SCRIPTS = ("mindmap_layout.js", "mindmap_viewer.js")
_MINDMAP_HTML_JS = "\n".join(
    (Path(__file__).parent / name).read_text(encoding="utf-8") for name in _VIEWER_SCRIPTS
)
