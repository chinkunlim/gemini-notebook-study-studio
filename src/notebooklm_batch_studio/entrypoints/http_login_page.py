"""Minimal strict-CSP HTML login page and stylesheet for remote Tailscale access (SPEC-039)."""

from __future__ import annotations

import html
import logging

logger = logging.getLogger(__name__)

LOGIN_CSS = """
:root { color-scheme: light dark; }
* { box-sizing: border-box; }
body {
  margin: 0;
  min-height: 100dvh;
  display: grid;
  place-items: center;
  padding: 20px;
  font-family: -apple-system, BlinkMacSystemFont, "Noto Sans TC", "PingFang TC", sans-serif;
  background: #0f1412;
  color: #eef3ef;
}
@media (prefers-color-scheme: light) {
  body { background: #f4f6f4; color: #16201a; }
  .card { background: #ffffff; border-color: #d6dfd9; }
  input { background: #f9fbf9; color: #16201a; border-color: #bcc9c0; }
}
.card {
  width: 100%;
  max-width: 400px;
  padding: 28px 24px;
  border-radius: 16px;
  background: #17201c;
  border: 1px solid #2b3a33;
  box-shadow: 0 12px 32px rgba(0, 0, 0, 0.28);
}
h1 { margin: 0 0 8px; font-size: 1.35rem; }
p { margin: 0 0 16px; line-height: 1.55; opacity: 0.86; font-size: 0.95rem; }
label { display: block; margin-bottom: 6px; font-weight: 600; font-size: 0.9rem; }
input[type="password"] {
  width: 100%;
  min-height: 48px;
  padding: 10px 12px;
  border-radius: 10px;
  border: 1px solid #3c5047;
  background: #0f1613;
  color: inherit;
  font-size: 16px;
  margin-bottom: 14px;
}
button {
  width: 100%;
  min-height: 48px;
  border: 0;
  border-radius: 10px;
  background: #48a878;
  color: #08150e;
  font-weight: 700;
  font-size: 1rem;
  cursor: pointer;
}
.err {
  margin: 0 0 14px;
  padding: 10px 12px;
  border-radius: 10px;
  background: rgba(220, 76, 76, 0.16);
  border: 1px solid rgba(220, 76, 76, 0.45);
  color: #ffb3b3;
  font-size: 0.9rem;
}
.hint { margin: 14px 0 0; font-size: 0.82rem; opacity: 0.72; }
code { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }
""".strip()


def safe_next_path(raw: str) -> str:
    """Validate that a post-login redirect target stays on this origin.

    Args:
        raw: Candidate relative URL path (with optional query string).

    Returns:
        Safe single-slash relative path, defaulting to `/`.
    """
    cleaned = (raw or "").strip()
    if not cleaned.startswith("/") or cleaned.startswith("//") or "\r" in cleaned or "\n" in cleaned:
        return "/"
    return cleaned


def render_login_html(next_path: str, error_message: str = "") -> str:
    """Render the strict-CSP Traditional Chinese login form for remote browsers.

    Args:
        next_path: Relative path to redirect to after successful login.
        error_message: Optional error message to show above the form.

    Returns:
        Complete HTML5 document string.
    """
    safe_next = html.escape(safe_next_path(next_path), quote=True)
    err_block = f'<div class="err" role="alert">{html.escape(error_message)}</div>' if error_message else ""
    return (
        "<!doctype html>"
        '<html lang="zh-Hant"><head>'
        '<meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        "<title>遠端裝置登入 — Gemini Notebook 學習工作室</title>"
        '<link rel="stylesheet" href="/_auth/login.css">'
        '</head><body><main class="card">'
        "<h1>遠端裝置登入</h1>"
        "<p>請輸入 Mac 專案 <code>.env</code> 內的 <code>HTTP_API_TOKEN</code>，"
        "登入一次後會記住這台裝置。</p>"
        f"{err_block}"
        '<form method="post" action="/_auth/login">'
        f'<input type="hidden" name="next" value="{safe_next}">'
        '<label for="token">API Token</label>'
        '<input id="token" name="token" type="password" autocomplete="current-password" required autofocus>'
        '<button type="submit">登入工作室</button>'
        "</form>"
        '<p class="hint">在 Mac 執行 <code>grep HTTP_API_TOKEN .env</code> 即可查看 Token。</p>'
        "</main></body></html>"
    )
