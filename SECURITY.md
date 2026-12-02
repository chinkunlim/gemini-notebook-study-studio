# Security Policy / 安全性政策

## Supported versions / 支援的版本

Only the latest release receives security fixes. / 只有最新發布的版本會收到安全修補。

## Reporting a vulnerability / 回報漏洞

Please **do not open a public issue** for security problems. Use GitHub's
**Report a vulnerability** (private vulnerability reporting) instead.
請不要在公開的 issue 回報安全問題，改用 GitHub 的「Report a vulnerability」私下回報。

Include what you found, how to reproduce it, and the version (`git describe --tags`).
You can expect a first answer within 7 days.

## Scope / 範圍

This tool runs on your own computer and binds to `127.0.0.1`. Your study data, database and Gemini
Notebook sign-in stay on your machine (`DATA_DIR`, `~/.config/...`). Relevant reports include, for example:
cross-site requests that change data, path traversal outside the data folder, leaking the remote access
token, or escaping the page's Content Security Policy.
本工具在你自己的電腦執行並只綁定 127.0.0.1；學習資料、資料庫與登入資料都只存在你的電腦。
