"""Playwright-compatible Locator backed by on-demand CDP evaluation (Refs: ISSUE-107)."""

from __future__ import annotations

import json
import logging
import time
from typing import Any

logger = logging.getLogger(__name__)

# Self-contained JS resolver evaluated on demand via Runtime.evaluate (no Runtime.enable).
_RESOLVE_JS = r"""
((steps, action, arg) => {
  function splitParts(sel) {
    const out = [];
    let cur = '';
    let quote = '';
    let depth = 0;
    for (let i = 0; i < sel.length; i++) {
      const ch = sel[i];
      if (quote) {
        cur += ch;
        if (ch === quote && sel[i - 1] !== '\\') quote = '';
        continue;
      }
      if (ch === '"' || ch === "'") { quote = ch; cur += ch; continue; }
      if (ch === '(' || ch === '[') { depth++; cur += ch; continue; }
      if (ch === ')' || ch === ']') { depth = Math.max(0, depth - 1); cur += ch; continue; }
      if (ch === ',' && depth === 0) {
        if (cur.trim()) out.push(cur.trim());
        cur = '';
        continue;
      }
      cur += ch;
    }
    if (cur.trim()) out.push(cur.trim());
    return out;
  }

  function matchSingle(root, part) {
    const hasNestedText = part.match(/^(.*):has\(([^()]+):has-text\((["'])(.*?)\3\)\)(.*)$/);
    if (hasNestedText) {
      const base = (hasNestedText[1] + hasNestedText[5]).trim() || '*';
      const innerSel = hasNestedText[2].trim() || '*';
      const needle = hasNestedText[4];
      return Array.from(root.querySelectorAll(base)).filter(el =>
        Array.from(el.querySelectorAll(innerSel)).some(c =>
          (c.innerText || c.textContent || '').includes(needle)
        )
      );
    }
    const textMatch = part.match(/^(.*?):has-text\((["'])(.*?)\2\)(.*)$/);
    if (textMatch) {
      const base = (textMatch[1] + textMatch[4]).trim() || '*';
      const needle = textMatch[3];
      return Array.from(root.querySelectorAll(base)).filter(el =>
        (el.innerText || el.textContent || '').includes(needle)
      );
    }
    try {
      return Array.from(root.querySelectorAll(part));
    } catch (_err) {
      return [];
    }
  }

  function queryStep(roots, step) {
    const collected = [];
    const seen = new Set();
    for (const root of roots) {
      let matches = [];
      if (step.kind === 'text') {
        const needle = step.sel;
        const exact = Boolean(step.exact);
        const tagList = 'a, button, span, div, p, li, gem-menu-item, [role="menuitem"]';
        const candidates = root.querySelectorAll(tagList);
        matches = Array.from(candidates).filter(el => {
          const txt = (el.innerText || el.textContent || '').trim();
          return exact ? txt === needle : txt.includes(needle);
        });
      } else {
        const parts = step.parts || splitParts(step.sel);
        for (const p of parts) {
          for (const el of matchSingle(root, p)) {
            matches.push(el);
          }
        }
      }
      for (const el of matches) {
        if (!seen.has(el)) { seen.add(el); collected.push(el); }
      }
    }
    if (step.index === 0) return collected.length ? [collected[0]] : [];
    if (step.index === -1) return collected.length ? [collected[collected.length - 1]] : [];
    if (typeof step.index === 'number' && step.index > 0) {
      return step.index < collected.length ? [collected[step.index]] : [];
    }
    return collected;
  }

  let current = [document];
  for (const step of steps) {
    current = queryStep(current, step);
    if (!current.length) break;
  }

  if (action === 'count') return current.length;
  const el = current[0];
  if (!el) return null;

  if (action === 'is_visible') {
    const st = window.getComputedStyle(el);
    if (st.display === 'none' || st.visibility === 'hidden' || st.opacity === '0') return false;
    const rect = el.getBoundingClientRect();
    return rect.width > 0 || rect.height > 0 || el.getClientRects().length > 0;
  }
  if (action === 'is_enabled') {
    return !el.disabled && el.getAttribute('aria-disabled') !== 'true';
  }
  if (action === 'inner_text') {
    return String(el.innerText || el.textContent || '');
  }
  if (action === 'get_attribute') {
    return el.getAttribute(arg);
  }
  if (action === 'scroll_and_box') {
    const st = window.getComputedStyle(el);
    if (st.display === 'none' || st.visibility === 'hidden') return { ok: false };
    if (el.disabled || el.getAttribute('aria-disabled') === 'true') return { ok: false };
    el.scrollIntoView({ block: 'center', inline: 'center' });
    const rect = el.getBoundingClientRect();
    if (rect.width <= 0 && rect.height <= 0) return { ok: false };
    return { ok: true, x: rect.left + rect.width / 2, y: rect.top + rect.height / 2 };
  }
  if (action === 'prepare_fill') {
    el.scrollIntoView({ block: 'center', inline: 'center' });
    el.focus();
    if ('value' in el) {
      el.value = '';
      el.dispatchEvent(new Event('input', { bubbles: true }));
    } else if (el.isContentEditable) {
      document.execCommand('selectAll', false, null);
      document.execCommand('delete', false, null);
    }
    return true;
  }
  if (action === 'eval_fn') {
    const fn = eval('(' + arg + ')');
    return fn(el);
  }
  return null;
})
"""


def _split_top_level_selectors(selector: str) -> list[str]:
    """Split a comma-separated CSS selector string outside quotes, brackets, and parens.

    Args:
        selector: Raw CSS/Playwright selector string.

    Returns:
        List of trimmed individual selector parts.
    """
    parts: list[str] = []
    cur: list[str] = []
    quote = ""
    depth = 0
    prev = ""
    for ch in selector:
        if quote:
            cur.append(ch)
            if ch == quote and prev != "\\":
                quote = ""
            prev = ch
            continue
        if ch in ('"', "'"):
            quote = ch
        elif ch in ("(", "["):
            depth += 1
        elif ch in (")", "]"):
            depth = max(0, depth - 1)
        elif ch == "," and depth == 0:
            part = "".join(cur).strip()
            if part:
                parts.append(part)
            cur = []
            prev = ch
            continue
        cur.append(ch)
        prev = ch
    tail = "".join(cur).strip()
    if tail:
        parts.append(tail)
    return parts


class CdpLocator:
    """Playwright-compatible Locator backed by on-demand CDP evaluation."""

    def __init__(
        self,
        page: Any,
        steps: list[dict[str, Any]],
    ) -> None:
        """Initialize a locator with a chain of selector steps.

        Args:
            page: Owning CdpPage instance.
            steps: Ordered selector resolution steps.
        """
        self._page = page
        self._steps = steps

    def _with_index(self, index: int) -> CdpLocator:
        """Return a copy of this locator pinned to a specific match index.

        Args:
            index: Element index (`0` for first, `-1` for last).

        Returns:
            Scoped CdpLocator.
        """
        if not self._steps:
            return self
        updated = [*self._steps[:-1], {**self._steps[-1], "index": index}]
        return CdpLocator(self._page, updated)

    @property
    def first(self) -> CdpLocator:
        """Return a locator targeting the first matched element."""
        return self._with_index(0)

    @property
    def last(self) -> CdpLocator:
        """Return a locator targeting the last matched element."""
        return self._with_index(-1)

    def nth(self, index: int) -> CdpLocator:
        """Return a locator targeting the `index`-th matched element.

        Args:
            index: Zero-based element index.

        Returns:
            Scoped CdpLocator.
        """
        return self._with_index(index)

    def locator(self, selector: str) -> CdpLocator:
        """Chain a sub-selector inside the element(s) matched by this locator.

        Args:
            selector: Child CSS/Playwright selector string.

        Returns:
            Scoped CdpLocator.
        """
        step = {"kind": "css", "sel": selector, "parts": _split_top_level_selectors(selector), "index": None}
        return CdpLocator(self._page, [*self._steps, step])

    def _run_action(self, action: str, arg: Any = None) -> Any:
        """Execute `_RESOLVE_JS` on the page for this locator's step chain.

        Args:
            action: JS action name (`count`, `is_visible`, `click`, etc.).
            arg: Optional JSON-serializable action argument.

        Returns:
            Action result value from Chrome.
        """
        steps_json = json.dumps(self._steps)
        arg_json = json.dumps(arg)
        expr = f"({_RESOLVE_JS})({steps_json}, {json.dumps(action)}, {arg_json})"
        return self._page.evaluate(expr)

    def count(self) -> int:
        """Return the number of DOM elements currently matched.

        Returns:
            Integer match count.
        """
        val = self._run_action("count")
        return int(val or 0)

    def is_visible(self) -> bool:
        """Return True if the first matched element is visible in the layout."""
        return bool(self._run_action("is_visible"))

    def is_enabled(self) -> bool:
        """Return True if the first matched element is enabled."""
        return bool(self._run_action("is_enabled"))

    def inner_text(self) -> str:
        """Return the rendered innerText of the first matched element."""
        val = self._run_action("inner_text")
        return "" if val is None else str(val)

    def get_attribute(self, name: str) -> str | None:
        """Return an attribute value from the first matched element.

        Args:
            name: Attribute name.

        Returns:
            Attribute value string or None.
        """
        val = self._run_action("get_attribute", name)
        return None if val is None else str(val)

    def click(self, timeout: int = 30000) -> None:
        """Wait until the element is clickable, then dispatch real mouse events.

        Args:
            timeout: Maximum wait time in milliseconds.

        Raises:
            TimeoutError: If the element does not become clickable in time.
        """
        deadline = time.time() + max(timeout, 100) / 1000.0
        box: dict[str, Any] | None = None
        while time.time() < deadline:
            res = self._run_action("scroll_and_box")
            if isinstance(res, dict) and res.get("ok"):
                box = res
                break
            time.sleep(0.15)
        if box is None:
            raise TimeoutError(f"Element not clickable within {timeout}ms: {self._steps}")
        x = float(box["x"])
        y = float(box["y"])
        self._page.transport.send("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": x, "y": y})
        self._page.transport.send(
            "Input.dispatchMouseEvent",
            {"type": "mousePressed", "x": x, "y": y, "button": "left", "clickCount": 1},
        )
        self._page.transport.send(
            "Input.dispatchMouseEvent",
            {"type": "mouseReleased", "x": x, "y": y, "button": "left", "clickCount": 1},
        )

    def fill(self, text: str) -> None:
        """Focus the matched input/editor, clear existing text, and insert `text`.

        Args:
            text: Replacement text.
        """
        ok = self._run_action("prepare_fill")
        if not ok:
            raise RuntimeError(f"Cannot focus element for fill: {self._steps}")
        if text:
            self._page.transport.send("Input.insertText", {"text": text})

    def evaluate(self, js_fn: str) -> Any:
        """Evaluate a JS function `(el) => ...` against the matched element.

        Args:
            js_fn: JavaScript function source string.

        Returns:
            JSON-serializable return value from Chrome.
        """
        return self._run_action("eval_fn", js_fn)

    def set_input_files(self, file_paths: list[str] | str) -> None:
        """Attach local file path(s) to a matched `<input type="file">` via CDP DOM API.

        Args:
            file_paths: Single path or list of local file paths.
        """
        paths = [file_paths] if isinstance(file_paths, str) else list(file_paths)
        doc = self._page.transport.send("DOM.getDocument", {"depth": 0})
        root_id = int(doc["root"]["nodeId"])
        sel = self._steps[-1]["sel"] if self._steps else 'input[type="file"]'
        idx = self._steps[-1].get("index") if self._steps else 0
        res = self._page.transport.send("DOM.querySelectorAll", {"nodeId": root_id, "selector": sel})
        node_ids = res.get("nodeIds") or []
        if not node_ids:
            raise RuntimeError(f"File input not found for selector: {sel}")
        target_id = node_ids[-1] if idx == -1 else node_ids[idx or 0]
        self._page.transport.send("DOM.setFileInputFiles", {"nodeId": target_id, "files": paths})
