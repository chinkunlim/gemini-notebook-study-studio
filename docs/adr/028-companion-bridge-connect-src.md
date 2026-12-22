# ADR-028：儀表板 CSP 只多允許 ESP32 Companion 本機 Bridge（ws://127.0.0.1:8765）

- **狀態**：Accepted <!-- Proposed | Accepted | Superseded by ADR-NNN -->
- **日期**：2026-12-13
- **Agent**：`claude-code`
- **任務**：`TASK-001`

## 1. 背景與問題

桌面裝置 ESP32 Companion 透過 Mac 上的 BLE Bridge 提供 ws://127.0.0.1:8765。原本 connect-src 'self' 讓頁面完全連不上，裝置整合從未生效。

## 2. 評估過的方案

| 方案 | 優點 | 缺點 |
|---|---|---|
| A：connect-src 加入精確的 `ws://127.0.0.1:8765` | 改動最小、延遲最低；其他對外連線仍全部封鎖 | 埠號寫死，要改時三處同步 |
| B：後端新增 WebSocket 代理，頁面只連 'self' | CSP 完全不用動 | 多一個常駐連線與程式碼；後端要依賴 Bridge 是否在線 |
| C：connect-src 放寬為 `ws:` | 最省事 | 頁面可連任何 WebSocket，失去 CSP 防外洩的意義 |

## 3. 決策與理由

connect-src 只加入 ws://127.0.0.1:8765 一個精確來源（不用 ws: 或 *），Bridge 本身只綁 127.0.0.1 並檢查 Origin。不走後端代理：專注與播放器狀態本來就在頁面，代理只會多一跳延遲。

## 4. 影響與代價

對外資料外洩仍被擋；新增的風險是本機其他程式若佔用 8765 埠可收到專注與播放狀態（不含個資與秘密）。改埠號時要同步改 CSP、studio-companion.js 與 Bridge。

## 相關文件

- [SPEC-038](../specs/038-esp32-companion-bridge.md)
- [SPEC-044](../specs/044-companion-focus-log.md)
- [SPEC-045](../specs/045-companion-follows-page-course.md)
