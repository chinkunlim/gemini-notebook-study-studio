# ISSUE-123：設定層不讀 secrets.env，照 doctor 建議搬秘密後遠端登入會失效

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-29
- **Agent**：`claude-code`
- **任務**：`TASK-002`

## 1. 現象

框架 v3.25.0 起（母版的「API key 放 secrets.env」決策），`agentctl doctor` 警告 `.env 有秘密：HTTP_API_TOKEN、HTTP_LOGIN_PASSWORD`，建議執行 `agentctl secrets move` 把它們搬到 `~/.config/notebooklm-batch-studio/secrets.env`（權限 600）。

- **錯誤訊息**：搬移前發現，沒有實際發生；若照做，`http_api_token`／`http_login_password` 會變成空字串，遠端裝置（Tailscale）的 token 檢查與帳密登入失效。
- **重現步驟**：把 `HTTP_API_TOKEN=x` 只寫在 `~/.config/notebooklm-batch-studio/secrets.env`，`load_config().http_api_token` 是 `""`。
- **影響範圍**：遠端登入（`entrypoints/http_token.py`、登入頁）。

## 2. 根本原因

這個專案的設定層早於母版的 secrets.env 決策：`settings.load_config` 只呼叫 `load_dotenv_file(PROJECT_ROOT / ".env")`，沒有讀憑證資料夾的 `secrets.env`；新專案範本的 `load_config` 已會在 `.env` 之後讀它，但框架更新不會改寫專案自己的設定層。

## 3. 修正或規避方式

- `config/data_paths.py` 新增 `credentials_dir()`（`~/.config/<[project] name>`，與 `agentctl secrets move` 相同）與 `load_local_env_files()`：先讀 `.env`，再讀 `secrets.env`；每次啟動把 `.env`、`secrets.env` 收緊為 600、憑證資料夾 700；資料夾不存在時不建立。
- `settings.load_config` 改呼叫 `load_local_env_files(PROJECT_ROOT)`；測試隔離守衛（`tests/__init__.py`）同時停用它，測試不讀真實的 `.env` 與 `secrets.env`。
- 登入頁提示、`.env.example`、README 改指向 `secrets.env`。
- 搬移本身（`agentctl secrets move`）在程式改好、測試通過後才執行。

## 4. 防回歸

- `tests/test_secrets_env.py::SecretsEnvTest::test_secrets_moved_out_of_dotenv_are_still_read`
- `tests/test_secrets_env.py::SecretsEnvTest::test_missing_secrets_file_is_fine`
- `tests/test_secrets_env.py::SecretsEnvTest::test_permissions_are_tightened`
- `tests/test_secrets_env.py::SecretsEnvTest::test_credential_folder_is_not_created`
- `tests/test_secrets_env.py::SecretsEnvTest::test_folder_follows_the_project_name`
