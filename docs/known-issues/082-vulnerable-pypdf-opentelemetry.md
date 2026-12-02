# ISSUE-082：依賴有已知漏洞：pypdf 6.21.1（10 個 CVE）、opentelemetry-api 1.45.1（1 個）

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-02
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

第一次執行 pip-audit 找到 11 個已知漏洞。

- **錯誤訊息**：`pip-audit`：`pypdf 6.21.1 CVE-2026-115572 … CVE-2026-119209（10 個）`、`opentelemetry-api 1.45.1 CVE-2026-126360`。
- **重現步驟**：`uv run pip-audit --skip-editable`。
- **影響範圍**：讀取使用者的課本與講義 PDF（課本切割、講義檢查）；opentelemetry 為間接依賴。

## 2. 根本原因

依賴從未做漏洞掃描；pypdf 用來讀取使用者的課本 PDF（不可信輸入）。

## 3. 修正或規避方式

pypdf 升到 6.21.4（限制 <7，避免大版本變動）、opentelemetry-api 升到 1.45.3；pip-audit 結果 0。（相關程式碼註解加 `Refs: ISSUE-082`）

## 4. 防回歸

CI 每次執行 uv run pip-audit --skip-editable（SPEC-031 R8）；課本切割測試通過。
