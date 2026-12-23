"""SPEC-030: the dashboard runs without inline scripts, so its CSP drops script-src 'unsafe-inline'.

Covers S1 (CSP header), S2 (no on* attributes / inline <script>), S3 (every data-on-* calls a function
defined in static/*.js), S4/S5 (the action parser never evaluates code; run through Node when present),
and S6 (generated artifact documents keep their own CSP so their inline scripts still run).
"""

from __future__ import annotations

import json
import logging
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from notebooklm_batch_studio.adapters.db.base import Base
from notebooklm_batch_studio.adapters.db.session import create_db_engine
from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.entrypoints.api import create_app
from notebooklm_batch_studio.entrypoints.http_middleware import (
    ARTIFACT_DOCUMENT_CSP,
    CONTENT_SECURITY_POLICY,
)

logger = logging.getLogger(__name__)

STATIC = Path(__file__).resolve().parents[1] / "src" / "notebooklm_batch_studio" / "entrypoints" / "static"
INLINE_HANDLER = re.compile(
    r"""[\s`'"]on(click|change|input|keydown|keyup|submit|load|error|mouse\w+|focus|blur)\s*=\s*["'`]"""
)
INLINE_SCRIPT = re.compile(r"<script(?![^>]*\bsrc=)[^>]*>", re.IGNORECASE)
DATA_ON = re.compile(r"""data-on-(?:click|change|input|keydown|submit)="([^"]*)\"""")
FUNCTION_DECL = re.compile(r"^\s*(?:async\s+)?function\s+([A-Za-z_$][\w$]*)\s*\(", re.MULTILINE)
CALLEE = re.compile(r"(?:^|;)\s*([A-Za-z_$][\w$]*)\s*\(")
BUILTIN_STATEMENTS = {"event"}


def _sources() -> dict[str, str]:
    """Read the dashboard HTML and every first-party script (vendor excluded).

    Returns:
        Mapping of file name to text.
    """
    files = [STATIC / "index.html", *sorted(STATIC.glob("*.js"))]
    return {f.name: f.read_text(encoding="utf-8") for f in files}


def _defined_functions(sources: dict[str, str]) -> set[str]:
    """Collect names declared with `function name(` or `async function name(` in static scripts.

    Args:
        sources: Output of `_sources`.

    Returns:
        Declared function names.
    """
    names: set[str] = set()
    for name, text in sources.items():
        if name.endswith(".js"):
            names.update(
                re.findall(r"^\s*(?:async\s+)?function\s+([A-Za-z_$][\w$]*)\s*\(", text, re.MULTILINE)
            )
    return names


class StrictCspHeaderTest(unittest.TestCase):
    """@spec SPEC-030 S1, S6: header values."""

    def setUp(self) -> None:
        """Build an app on an empty temp data dir."""
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        data_dir = Path(self.tmp.name) / "data"
        self.cfg = AppConfig(
            app_env="test",
            log_to_file=False,
            data_dir=data_dir,
            database_url=f"sqlite:///{data_dir / 'db' / 'app.db'}",
            http_allowed_hosts=("127.0.0.1", "localhost", "testserver"),
        )
        self.cfg.db_dir.mkdir(parents=True, exist_ok=True)
        Base.metadata.create_all(create_db_engine(self.cfg.database_url))

    def test_dashboard_csp_has_no_unsafe_inline_script(self) -> None:
        """@spec SPEC-030 S1: script-src is 'self' only."""
        csp = TestClient(create_app(config=self.cfg)).get("/").headers["content-security-policy"]
        script_src = next(part for part in csp.split(";") if part.strip().startswith("script-src"))
        self.assertEqual(script_src.strip(), "script-src 'self'")
        # SPEC-031 S8: no inline styles either
        style_src = next(part for part in csp.split(";") if part.strip().startswith("style-src"))
        self.assertEqual(style_src.strip(), "style-src 'self'")
        self.assertEqual(csp, CONTENT_SECURITY_POLICY)

    def test_connect_src_allows_only_self_and_companion_bridge(self) -> None:
        """SPEC-038 S1: the only extra destination is the local ESP32 Companion bridge."""
        parts = [part.strip() for part in CONTENT_SECURITY_POLICY.split(";")]
        connect_src = next(part for part in parts if part.startswith("connect-src"))
        self.assertEqual(connect_src, "connect-src 'self' ws://127.0.0.1:8765")

    def test_artifact_document_csp_allows_its_inline_script_only_there(self) -> None:
        """S6: generated documents get their own policy that still blocks exfiltration."""
        self.assertIn("script-src 'self' 'unsafe-inline'", ARTIFACT_DOCUMENT_CSP)
        self.assertIn("connect-src 'self'", ARTIFACT_DOCUMENT_CSP)
        self.assertIn("form-action 'none'", ARTIFACT_DOCUMENT_CSP)
        self.assertIn("object-src 'none'", ARTIFACT_DOCUMENT_CSP)


class NoInlineCodeTest(unittest.TestCase):
    """@spec SPEC-030 S2, S3: static sources."""

    def setUp(self) -> None:
        """Read the sources once."""
        self.sources = _sources()

    def test_no_inline_event_attributes(self) -> None:
        """S2: no on<event>= attribute in index.html or generated HTML."""
        hits = [
            f"{name}:{m.group(0).strip()}"
            for name, text in self.sources.items()
            for m in INLINE_HANDLER.finditer(text)
        ]
        self.assertEqual(hits, [])

    def test_no_style_attributes(self) -> None:
        """SPEC-031 S8: markup uses data-style (applied by studio-styles.js), never style=."""
        hits = [
            f"{name}:{m.group(0)}"
            for name, text in self.sources.items()
            if name != "studio-styles.js"
            for m in re.finditer(r"(?<![-\w])style=[\"']", text)
        ]
        self.assertEqual(hits, [])

    def test_no_inline_script_blocks(self) -> None:
        """S2: every <script> in index.html loads a file."""
        self.assertEqual(INLINE_SCRIPT.findall(self.sources["index.html"]), [])

    def test_every_action_calls_a_declared_function(self) -> None:
        """S3: data-on-* only names functions declared in static/*.js."""
        defined = _defined_functions(self.sources)
        missing = set()
        for text in self.sources.values():
            for script in DATA_ON.findall(text):
                for callee in CALLEE.findall(script):
                    if callee not in defined and callee not in BUILTIN_STATEMENTS:
                        missing.add(callee)
        self.assertEqual(sorted(missing), [])

    def test_actions_script_loads_first(self) -> None:
        """The dispatcher and the boot script load before the page scripts."""
        html = self.sources["index.html"]
        self.assertLess(html.index("studio-boot.js"), html.index("</head>"))
        self.assertLess(html.index("studio-actions.js"), html.index("studio-core.js"))


NODE_HARNESS = r"""
const { parseActionScript, resolveArg } = require(process.argv[2]);
const out = {};
const el = { value: 'v', checked: true, dataset: { code: "a'b" } };
const ev = { key: 'Enter' };
function run(src) {
  try {
    return parseActionScript(src).map(c => ({ fn: c.fn, args: c.args.map(a => resolveArg(a, el, ev)) }));
  }
  catch (e) { return 'ERR:' + e.message; }
}
out.simple = run("go('queue')");
out.multi = run("event.stopPropagation(); remove(3, -1.5, true, null)");
out.objs = run("regen('x', { label: 'v2', nextVersion: 2 }, [1, 'a'])");
out.ctx = run("pick(this.value, this.checked, this.dataset.code, event)");
out.injection = run('save(' + JSON.stringify("'); alert(1); ('") + ')');
out.rawInjection = run("save(''); alert(1); ('')");
out.badExpr = run("go(a + 1)");
out.badMember = run("window.location.assign('x')");
out.escaped = run("say(\"he said \\\"hi\\\"\")");
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "Node.js not installed")
class ActionParserTest(unittest.TestCase):
    """@spec SPEC-030 S4, S5: the restricted parser in studio-actions.js."""

    @classmethod
    def setUpClass(cls) -> None:
        """Run the harness once."""
        with tempfile.TemporaryDirectory() as tmp:
            harness = Path(tmp) / "harness.js"
            harness.write_text(NODE_HARNESS, encoding="utf-8")
            done = subprocess.run(
                ["node", str(harness), str(STATIC / "studio-actions.js")],
                capture_output=True,
                text=True,
                timeout=30,
                check=True,
            )
        cls.out = json.loads(done.stdout)

    def test_simple_call(self) -> None:
        """One call with a string literal."""
        self.assertEqual(self.out["simple"], [{"fn": "go", "args": ["queue"]}])

    def test_event_statements_and_literals(self) -> None:
        """event.stopPropagation() plus numbers, booleans and null."""
        self.assertEqual(
            self.out["multi"],
            [{"fn": "event.stopPropagation", "args": []}, {"fn": "remove", "args": [3, -1.5, True, None]}],
        )

    def test_object_and_array_literals(self) -> None:
        """Object and array literals become plain values."""
        self.assertEqual(
            self.out["objs"], [{"fn": "regen", "args": ["x", {"label": "v2", "nextVersion": 2}, [1, "a"]]}]
        )

    def test_this_and_event_references(self) -> None:
        """this.value / this.checked / this.dataset.x / event resolve against the element."""
        self.assertEqual(self.out["ctx"], [{"fn": "pick", "args": ["v", True, "a'b", {"key": "Enter"}]}])

    def test_injected_quote_stays_a_string(self) -> None:
        """S5: an escaped quote never ends the literal, so alert() is not a call."""
        self.assertEqual(self.out["injection"], [{"fn": "save", "args": ["'); alert(1); ('"]}])
        # Unescaped, the text is not valid action grammar, so nothing at all runs
        self.assertTrue(str(self.out["rawInjection"]).startswith("ERR:"))

    def test_expressions_and_member_calls_are_rejected(self) -> None:
        """S4: anything outside the grammar is an error, never evaluated."""
        self.assertTrue(str(self.out["badExpr"]).startswith("ERR:"))
        self.assertTrue(str(self.out["badMember"]).startswith("ERR:"))

    def test_double_quoted_escapes(self) -> None:
        """Escaped double quotes inside a double-quoted string."""
        self.assertEqual(self.out["escaped"], [{"fn": "say", "args": ['he said "hi"']}])


if __name__ == "__main__":
    unittest.main()
