# 抓取方式总览（Acquisition Methods）

> 目标：面对任何一个 AI 工具/网页，能快速判断"用什么方式拿、代价多大、值不值得做"。
> 原则：**能本地读就不联网；能官方导出就不抓包；能抓包就不动 GUI；GUI/OCR 只做兜底。**

## 决策树

```
数据在本机？
├─ 是 → 找本地文件/SQLite/JSONL（最稳，无登录）
└─ 否 → 有官方导出？
        ├─ 是 → 官方导出 + importer（稳定，推荐）
        └─ 否 → 有官方 API？
                ├─ 是 → 官方 API（需 key，适合自己的调用日志）
                └─ 否 → 网页端
                        ├─ 有私有 API（DevTools 能看到 JSON 请求）→ 扩展/脚本调接口
                        ├─ 只能 DOM → 扩展抓 DOM（易碎）
                        └─ 连 DOM 都不稳 → GUI 自动化 / 截图 OCR / 手动复制
```

## 0. 方式对照表

| 方式 | 稳定性 | 成本 | 增量 | 登录 | 典型场景 |
|---|---|---|---|---|---|
| 本地 JSONL/SQLite | 高 | 低 | ✅ | 不需要 | Claude Code、Codex、OpenCode、桌面客户端 |
| 官方导出 | 高 | 低（手动） | ❌ 整包 | 需要 | ChatGPT、Claude、Gemini Takeout |
| 官方 API | 高 | 中（key/费用） | ✅ | key | 自己的 API 调用日志、企业版 |
| 网页私域 API | 中 | 中 | ✅ | cookie/token | 豆包、Kimi、DeepSeek |
| 浏览器扩展 | 中 | 中 | ✅ | 复用登录态 | 无官方导出的网页 |
| DOM 抓取 | 低 | 中 | ⚠️ | cookie | 接口加密/难解析时的兜底 |
| GUI 自动化 | 低 | 高 | ⚠️ | 桌面登录 | 桌面 App、无本地库可读 |
| 截图/OCR | 低 | 高 | ❌ | - | 最后兜底 |
| 手动复制 | 高（单条） | 高 | ❌ | - | 少量重要对话 |

---

## 1. 本地文件（首选）

**找什么**：JSONL、SQLite、LevelDB、Markdown、日志。

**Windows 常见位置**
- `%USERPROFILE%\.claude\projects\**\*.jsonl`（Claude Code）
- `%USERPROFILE%\.codex\sessions\**\*.jsonl`（Codex）
- `%USERPROFILE%\.local\share\opencode\opencode.db`（OpenCode）
- `%APPDATA%\<App>\`、`%LOCALAPPDATA%\<App>\`（Electron 客户端）
- VS Code：`%APPDATA%\Code\User\globalStorage\state.vscdb`（Copilot/Cline/Roo 等）
- Cursor：`%APPDATA%\Cursor\User\globalStorage\state.vscdb`

**macOS 常见位置**
- `~/Library/Application Support/<App>/`
- `~/.claude/`、`~/.codex/`、`~/.continue/`

**步骤**
1. 看安装目录/配置目录的时间戳，确认最近在用
2. `file`/`sqlite3 .tables`/`head` 判断格式
3. 只读复制一份再解析（别锁住原库）
4. 记录 `offset`/`last_id` 做增量

**注意**：Electron 的 SQLite 可能被锁；复制 `-wal/-shm` 一起；LevelDB 需要专用库。

---

## 2. 官方批量导出（次选，最稳）

| 平台 | 入口 | 产物 | 备注 |
|---|---|---|---|
| ChatGPT | Settings → Data controls → Export | `conversations.json`（树） | 最长 7 天；链接 24h；树要按 `current_node` 回溯 |
| Claude | Settings → Privacy → Export data | `conversations.json`（列表） | 手机端不能发起 |
| Gemini | Google Takeout | 活动记录 | 非标准对话 JSON |
| Perplexity / Poe / Character.AI | 账号设置里的导出 | JSON/HTML | 入口随版本变 |
| 企业版（Slack/Teams/WorkBuddy） | 管理后台导出 | JSON/Excel | 需管理员权限 |

**步骤**
1. 手动发起导出 → 下载 ZIP
2. 原件存 `data/00-inbox/chats/<platform>/`
3. importer 解析 → 统一 schema
4. 去重：会话 ID + 最后消息时间；整包替换旧会话

---

## 3. 官方 API / 网关日志

**适合**：自己的 API 调用、企业版、代理网关（LiteLLM/OneAPI/OpenRouter）。

**步骤**
1. 确认 API 是否提供历史查询（多数只提供"调用"不提供"历史"）
2. 没有历史就记录自己的请求日志（proxy 层）
3. 统一成 schema；按 `request_id` 去重

**注意**：API 日志 ≠ 网页聊天记录；两者不要混在一个会话里。

---

## 4. 网页私域 API（扩展/脚本）

**识别**：DevTools → Network → 筛选 XHR/Fetch → 找返回 JSON 的接口。

**步骤**
1. 打开目标页面并登录
2. Network 里找列表接口（`conversation/list`、`chain/single` 等）
3. 复制请求：URL、method、headers、body、cookie
4. 在页面上下文（扩展 content script）里 `fetch`，自动带 cookie
5. 分页：`anchor/index/cursor`，记录 `last_index`
6. 限速（200-500ms/请求），失败重试

**注意**
- 调试端口（`--remote-debugging-port`）会导致 Chrome/Edge 不解密 cookie → 显示未登录
- 优先在**普通模式**浏览器里用扩展
- 私有 API 随时变；用"最新页探测"自检增量

**已实现案例**：豆包 `/im/chain/single`（cmd 3100，anchor_index + direction）。

---

## 5. 浏览器扩展（无官方导出时）

**适合**：豆包、Kimi、DeepSeek 等只有网页端的平台。

**架构**
```
content script（页面上下文，带登录态）
  → 调私有 API / 抓 DOM
  → POST 到本地 127.0.0.1:8765
  → receiver 落盘 + 更新 state
```

**要点**
- `manifest.json` 的 `matches` 限定域名
- 只在 URL 带 `?whoami=...` 时启动，避免日常干扰
- 本地接收服务只监听 `127.0.0.1`
- 不把 cookie/token 写进日志

---

## 6. DOM 抓取（接口不可用时）

**步骤**
1. 找到消息容器选择器（尽量用 `data-*` 属性，少用层级）
2. 滚动加载：`scrollTop = scrollHeight`，等到高度稳定
3. 提取每条消息的 role/text/time
4. 用 `MutationObserver` 处理流式输出
5. 去重：文本哈希 + 时间

**缺点**：改版即失效；长对话性能差；图片/表格易丢。**只做兜底。**

---

## 7. GUI 自动化（桌面 App）

**工具**
- Windows：`pywinauto`、`pyautogui`、PowerShell + UIAutomation、`SendKeys`
- macOS：AppleScript、`cliclick`、Accessibility API

**步骤**
1. 枚举窗口/控件（`Inspect.exe` / Accessibility Inspector）
2. 优先用控件树取值，不依赖坐标
3. 坐标点击只做最后手段；先截图确认
4. 处理"窗口置顶抢焦点"（先取消 topmost）
5. 全流程录像/日志，便于复现

**风险**：分辨率/缩放/主题/语言变化都会失效；不要用于批量高频操作。

---

## 8. 截图 / OCR / 手动复制（兜底）

- 截图 + 视觉模型转述（本系统已有视觉子 agent 流程）
- 剪贴板历史工具（Ditto、Windows 剪贴板历史）
- 手动复制：保留 Markdown 格式；一次会话一个文件
- 适合：少量高价值对话、平台明确禁止自动化、临时取证

---

## 9. 调研一个新平台的清单

- [ ] 是否桌面端？安装目录/配置目录在哪？
- [ ] 是否 Electron？`resources/app.asar` 里有没有 API 地址
- [ ] 本地有没有 SQLite/LevelDB/JSONL？
- [ ] 设置里有没有"导出数据/下载副本"？
- [ ] 官方 API 是否提供历史？
- [ ] DevTools 里列表/详情接口是什么？分页参数？
- [ ] 登录态是 cookie 还是 bearer token？
- [ ] 是否有"分享链接"可以批量拿？
- [ ] 改版频率、反爬策略、ToS 限制？
- [ ] 值不值得做 adapter？（低频/一次性 → 手动或 OCR）

## 10. 合规与安全

- 只导出**自己账号**的数据；不碰他人内容
- 限速、低频；不绕过付费墙/权限
- 不上传任何数据到第三方；本地处理
- 开源时移除个人路径、cookie、导出样本
- 平台 ToS 可能禁止自动化；风险由使用者承担，文档中明确提示
