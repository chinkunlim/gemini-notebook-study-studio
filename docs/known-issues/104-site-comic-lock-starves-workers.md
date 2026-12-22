# ISSUE-104：LearningSiteRunner 與 ComicRunner 長時間持有筆記本鎖導致 Worker 饑餓

- **狀態**：Fixed
- **日期**：2026-12-20
- **Agent**：`antigravity`
- **相關**：`SPEC-046`、`services/learning_site_runner.py`、`services/comic_runner.py`

## 1. 症狀

當同一門課同時有兩筆 `learning_site`（例如 L1 與 L2）進入只有 2 個並行 Worker 的 `worker_pool` 時：
- Worker 1 正在輪詢 L1 完成狀態（最長可達 30 分鐘）。
- Worker 2 卡在 `async with sites.site_lock(nb_id):` 等候 L1 釋放鎖。
- 2 個 Worker 全部被佔用，導致佇列中其餘上百筆 `pending` 工作（測驗、報告等）完全無法推進。

## 2. 根因

舊版 `LearningSiteRunner`（SPEC-021）因對話 `chat.ask` 不會回傳 `artifact_id`，必須靠前後比對 Studio 清單差異猜出新產出，因此將「請求 + 輪詢等待」整段包在 `site_lock` 內。改用 Studio 原生 RPC（`generate_site` / `generate_comic`）後，送出當下即已取得精確 `artifact_id`，卻仍把整個 `_wait_until_done` 輪詢包在鎖內。

## 3. 解法與防線

1. `LearningSiteRunner._generate_and_wait` 在呼叫 `generate_site` 並取得 `site_id` 後，**不持有 `site_lock` 直接進入 `_wait_until_done`**；僅在舊版 `request_site` fallback 期間鎖住「取得 `before` ➔ 送出 ➔ 抓出新列」這段短步驟，取得 `site.id` 後即釋放鎖。
2. `ComicRunner.process` 同理移除輪詢期間的 `comic_lock`。
3. 於 `tests/test_studio_sites_comics.py` 新增並發測試 `test_studio_rpc_site_and_comic_do_not_hold_lock_while_polling` 鎖定此行為。
