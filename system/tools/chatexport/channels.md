# 渠道清单（状态表）

> 不记录任何人的会话数量与日期；只记录「这个渠道用什么方式拿、现在能不能用」。
> 每个 adapter 要标「最近验证日期」；坏的直接标 broken，不假装可用。

## A. 本机会话（无需登录）

| 渠道 | 原始位置 | 工具 | 状态 |
|---|---|---|---|
| OpenCode | `~/.local/share/opencode/opencode.db` | 官方 export / SQLite | ✅ 已实现（增量） |
| Claude Code | `~/.claude/projects/<项目>/<session>.jsonl` | `uvx claude-code-log`（MIT） | ✅ 已实现（增量） |
| Codex CLI | `~/.codex/sessions/YYYY/MM/DD/rollout-*.jsonl` | 内置 JSONL 解析 | ✅ 已实现（按项目索引） |
| Cursor / Windsurf / Cline | `%APPDATA%\<App>\User\globalStorage\state.vscdb` | 读 SQLite | 🧩 待接 |

## B. 官方批量导出（稳定，需手动请求）

| 渠道 | 入口 | 文件 | 备注 |
|---|---|---|---|
| ChatGPT | 设置 → 数据控制 → 导出数据 | `conversations.json`（树状） | 最长 7 天出包；链接 24h |
| Claude | 设置 → 隐私 → 导出数据 | `conversations.json`（列表） | 手机端不能发起 |
| Gemini | Google Takeout | 活动记录 | 格式非标准，需单独解析 |

## C. 网页无官方导出（接管浏览器 / 扩展）

| 渠道 | 方案 | 状态 |
|---|---|---|
| 豆包 | `websync.py doubao`（接管 Chrome/Edge） | ✅ 已实测（2026-12） |
| DeepSeek / Kimi / 元宝 / 通义 | 照 `adapters/web/doubao.py` 新增适配器 | 🧩 待接 |

## D. 不在范围

微信 / QQ / 邮件 / 浏览器书签——不是对话归档目标。
