# 渠道目录（Channel Catalog）

> 机器可读源：`channels.json`｜共 **127** 个渠道｜更新：2026-11-05
> 状态：✅ 已实现 · 📖 已登记方案（未实现） · 🧩 计划中
> **说明**：`acquisition` 是候选抓取方式，实际可用性需逐项核实；平台私有接口可能随时变化。

## 总览

| 类别 | 渠道数 | 已实现 |
|---|---|---|
| 本机代理 / IDE 会话 | 28 | 3 |
| 官方批量导出 | 16 | 0 |
| 网页私域 API / 扩展抓取 | 30 | 1 |
| 本地桌面客户端 | 16 | 0 |
| API / 网关日志 | 15 | 0 |
| 会议 / 语音转录 | 8 | 0 |
| IM / 客服 | 9 | 0 |
| 通用/兜底 | 5 | 0 |

## 本机代理 / IDE 会话（28）

| ID | 名称 | 厂商 | 抓取方式 | 增量 | 稳定性 | 状态 | 备注 |
|---|---|---|---|---|---|---|---|
| `claude-code` | Claude Code | Anthropic | 本地 JSONL | 字节 offset | high | ✅ 已实现 | ~/.claude/projects/**/*.jsonl；claude-code-log 转 md |
| `codex-cli` | Codex CLI | OpenAI | 本地 JSONL | 字节 offset | high | ✅ 已实现 | ~/.codex/sessions/**/rollout-*.jsonl |
| `opencode` | OpenCode | OpenCode | 本地数据库 / 官方 CLI | 消息 ID | high | ✅ 已实现 | opencode.db + `opencode export`；已支持增量 |
| `aider` | Aider | Aider | 本地 Markdown / 本地 JSONL | 字节 offset | high | 📖 已登记 | .aider.chat.history.md / .aider.input.history |
| `bolt-new` | Bolt.new | StackBlitz | 网页私域 API / GUI 自动化 | 会话级 | low | 📖 已登记 | 网页 IDE |
| `cline` | Cline | Cline | 本地 JSONL / 本地数据库 | 会话级 | high | 📖 已登记 | VS Code 扩展全局存储 |
| `codebuddy` | CodeBuddy | 腾讯 | 本地数据库 / GUI 自动化 | 会话级 | low | 📖 已登记 | 与 WorkBuddy 同族，桌面端 |
| `continue` | Continue | Continue | 本地 JSONL / 本地数据库 | 会话级 | medium | 📖 已登记 | ~/.continue/sessions |
| `cursor` | Cursor | Anysphere | 本地 SQLite / 本地数据库 | 会话级 | medium | 📖 已登记 | state.vscdb / workspaceStorage；聊天在 SQLite |
| `devin` | Devin | Cognition | 官方 API / 网页私域 API | 会话级 | low | 📖 已登记 | 云端，需账号导出/API |
| `gemini-cli` | Gemini CLI | Google | 本地 JSONL | 字节 offset | medium | 📖 已登记 | 会话缓存位置需按版本核实 |
| `copilot-vscode` | GitHub Copilot Chat (VS Code) | GitHub | 本地 SQLite | 会话级 | medium | 📖 已登记 | state.vscdb 内 chatSessions |
| `antigravity` | Google Antigravity | Google | 本地数据库 / 本地 JSONL | 待定 | low | 📖 已登记 | ~/.gemini/antigravity*，格式待逆向 |
| `jetbrains-ai` | JetBrains AI Assistant | JetBrains | 本地数据库 / 官方导出 | 会话级 | low | 📖 已登记 | IDE 缓存，格式随版本变 |
| `kiro` | Kiro | AWS | 本地数据库 | 会话级 | low | 📖 已登记 | Electron 客户端 |
| `lovable` | Lovable | Lovable | 网页私域 API | 会话级 | low | 📖 已登记 | 网页 |
| `openhands` | OpenHands | All Hands | 本地 JSONL / 官方导出 | 会话级 | medium | 📖 已登记 | 开源，轨迹文件可读 |
| `qoder` | Qoder | 阿里 | 本地数据库 | 会话级 | low | 📖 已登记 | Electron 客户端 |
| `raycast-ai` | Raycast AI | Raycast | 本地数据库 | 会话级 | low | 📖 已登记 | macOS 本地缓存 |
| `replit-agent` | Replit Agent | Replit | 官方导出 / 网页私域 API | 会话级 | low | 📖 已登记 | 云端 |
| `roo-code` | Roo Code | Roo | 本地 JSONL | 会话级 | high | 📖 已登记 | VS Code globalStorage 下 task 目录 |
| `tabby` | Tabby | TabbyML | 本地数据库 | 会话级 | low | 📖 已登记 | 自托管补全 |
| `trae` | Trae | 字节跳动 | 本地数据库 | 会话级 | low | 📖 已登记 | Electron 客户端 |
| `warp` | Warp AI | Warp | 本地数据库 | 会话级 | low | 📖 已登记 | 终端客户端 |
| `windsurf` | Windsurf | Codeium | 本地数据库 | 会话级 | medium | 📖 已登记 | Electron 本地库 |
| `workbuddy` | WorkBuddy | 腾讯 | 本地数据库 / 官方导出 / GUI 自动化 / 剪贴板/OCR | 会话级 | medium | 📖 已登记 | 桌面 Agent；企业后台「对话日志」可导 Excel（管理员）；个人端靠本地库/GUI |
| `zed-ai` | Zed AI | Zed | 本地 SQLite | 会话级 | medium | 📖 已登记 | Zed 本地数据库 |
| `v0` | v0 | Vercel | 网页私域 API | 会话级 | low | 📖 已登记 | 网页 |

## 官方批量导出（16）

| ID | 名称 | 厂商 | 抓取方式 | 增量 | 稳定性 | 状态 | 备注 |
|---|---|---|---|---|---|---|---|
| `character-ai` | Character.AI | Character.AI | 官方导出 | 整包快照 | medium | 📖 已登记 | Settings→Export Data |
| `chatgpt` | ChatGPT | OpenAI | 官方导出 | 整包快照 | high | 📖 已登记 | 设置→数据控制→导出；conversations.json（树） |
| `claude-web` | Claude | Anthropic | 官方导出 | 整包快照 | high | 📖 已登记 | 设置→隐私→导出；conversations.json（列表） |
| `gemini-takeout` | Gemini | Google | 官方导出 | 整包快照 | high | 📖 已登记 | Google Takeout / My Activity |
| `workspace-gemini` | Google Workspace Gemini | Google | 官方导出 | 整包快照 | low | 📖 已登记 | Takeout/eDiscovery |
| `grok` | Grok | xAI | 官方导出 | 整包快照 | low | 📖 已登记 | 账号数据下载（需核实） |
| `mistral-lechat` | Le Chat | Mistral | 官方导出 | 整包快照 | low | 📖 已登记 | 需核实 |
| `meta-ai` | Meta AI | Meta | 官方导出 | 整包快照 | low | 📖 已登记 | Meta 下载你的信息 |
| `m365-copilot` | Microsoft 365 Copilot | Microsoft | 官方导出 | 整包快照 | low | 📖 已登记 | eDiscovery/合规导出 |
| `copilot-ms` | Microsoft Copilot | Microsoft | 官方导出 | 整包快照 | medium | 📖 已登记 | 隐私仪表盘导出 |
| `notion-ai` | Notion AI | Notion | 官方导出 | 整包快照 | medium | 📖 已登记 | 随 Notion 工作区导出 |
| `perplexity` | Perplexity | Perplexity | 官方导出 | 整包快照 | medium | 📖 已登记 | 账号数据导出（入口需核实） |
| `pi` | Pi | Inflection | 官方导出 | 整包快照 | low | 📖 已登记 | 需核实 |
| `poe` | Poe | Quora | 官方导出 | 整包快照 | medium | 📖 已登记 | 账号数据导出 |
| `replika` | Replika | Luka | 官方导出 | 整包快照 | low | 📖 已登记 | 账号数据导出 |
| `slack-ai` | Slack AI | Salesforce | 官方导出 | 整包快照 | medium | 📖 已登记 | Slack Export（管理员） |

## 网页私域 API / 扩展抓取（30）

| ID | 名称 | 厂商 | 抓取方式 | 增量 | 稳定性 | 状态 | 备注 |
|---|---|---|---|---|---|---|---|
| `doubao` | 豆包 | 字节跳动 | 网页私域 API / 浏览器扩展 | 消息序号 | medium | ✅ 已实现 | 自研扩展；/im/chain/single 分页；已完成全量+增量 |
| `360-zhinao` | 360 智脑 | 360 | 网页私域 API | 会话级 | low | 📖 已登记 | 网页 |
| `chatgpt-web` | ChatGPT Web | OpenAI | DOM 抓取 / 网页私域 API | 会话级 | low | 📖 已登记 | 优先官方导出 |
| `claude-web-dom` | Claude Web (DOM) | Anthropic | DOM 抓取 | 会话级 | low | 📖 已登记 | 优先官方导出 |
| `copilot-web` | Copilot Web | Microsoft | 网页私域 API | 会话级 | low | 📖 已登记 | 网页 |
| `deepseek-web` | DeepSeek | 深度求索 | 网页私域 API / 浏览器扩展 | 会话级 | medium | 📖 已登记 | REST + Bearer token；无官方批量导出 |
| `gemini-web` | Gemini Web | Google | 网页私域 API / DOM 抓取 | 会话级 | low | 📖 已登记 | 优先 Takeout |
| `grok-web` | Grok Web | xAI | 网页私域 API | 会话级 | low | 📖 已登记 | 网页 |
| `huggingchat` | HuggingChat | Hugging Face | 网页私域 API / 本地数据库 | 会话级 | medium | 📖 已登记 | 开源网页 |
| `kimi` | Kimi | 月之暗面 | 网页私域 API / 浏览器扩展 | 会话级 | medium | 📖 已登记 | ConnectRPC/JSON + localStorage JWT；无官方批量导出 |
| `maxai` | MaxAI | MaxAI | 浏览器扩展 | 会话级 | low | 📖 已登记 | 聚合器 |
| `minimax` | MiniMax | MiniMax | 网页私域 API | 会话级 | low | 📖 已登记 | 网页 |
| `monica` | Monica | Monica | 浏览器扩展 / 网页私域 API | 会话级 | low | 📖 已登记 | 聚合器；本地缓存 |
| `perplexity-web` | Perplexity Web | Perplexity | 网页私域 API / DOM 抓取 | 会话级 | low | 📖 已登记 | 优先官方导出 |
| `phind` | Phind | Phind | 网页私域 API | 会话级 | low | 📖 已登记 | 网页 |
| `sider` | Sider | Sider | 浏览器扩展 | 会话级 | low | 📖 已登记 | 聚合器 |
| `youcom` | You.com | You.com | 网页私域 API | 会话级 | low | 📖 已登记 | 网页 |
| `sensetime` | 商量 SenseChat | 商汤 | 网页私域 API | 会话级 | low | 📖 已登记 | 网页 |
| `tiangong` | 天工 AI | 昆仑万维 | 网页私域 API | 会话级 | low | 📖 已登记 | 网页 |
| `quark-ai` | 夸克 AI | 阿里 | 网页私域 API / GUI 自动化 | 会话级 | low | 📖 已登记 | App/网页 |
| `wenxin` | 文心一言 | 百度 | 网页私域 API / 浏览器扩展 | 会话级 | medium | 📖 已登记 | 网页 |
| `xingye` | 星野 | MiniMax | 网页私域 API / GUI 自动化 | 会话级 | low | 📖 已登记 | 角色对话 App/网页 |
| `chatglm` | 智谱清言 | 智谱 | 网页私域 API / 浏览器扩展 | 会话级 | medium | 📖 已登记 | 网页 |
| `hailuo` | 海螺 AI | MiniMax | 网页私域 API | 会话级 | low | 📖 已登记 | 网页 |
| `catbox` | 猫箱 | 字节跳动 | 网页私域 API / GUI 自动化 | 会话级 | low | 📖 已登记 | 豆包智能体迁移产品 |
| `zhihu-zhida` | 知乎直答 | 知乎 | 网页私域 API | 会话级 | low | 📖 已登记 | 网页 |
| `metaso` | 秘塔 AI 搜索 | 秘塔 | 网页私域 API | 会话级 | low | 📖 已登记 | 网页 |
| `yuanbao` | 腾讯元宝 | 腾讯 | 网页私域 API / 浏览器扩展 | 会话级 | medium | 📖 已登记 | 网页/桌面 |
| `spark` | 讯飞星火 | 科大讯飞 | 网页私域 API | 会话级 | low | 📖 已登记 | 网页 |
| `qwen` | 通义千问 | 阿里 | 网页私域 API / 浏览器扩展 | 会话级 | medium | 📖 已登记 | 网页 API；需核实端点 |

## 本地桌面客户端（16）

| ID | 名称 | 厂商 | 抓取方式 | 增量 | 稳定性 | 状态 | 备注 |
|---|---|---|---|---|---|---|---|
| `anythingllm` | AnythingLLM | Mintplex | 本地 SQLite | 会话级 | high | 📖 已登记 | 自托管 SQLite |
| `boltai` | BoltAI | BoltAI | 本地数据库 | 会话级 | low | 📖 已登记 | macOS 本地库 |
| `chatgpt-desktop` | ChatGPT Desktop | OpenAI | 本地数据库 | 会话级 | medium | 📖 已登记 | Electron/本地缓存，随版本变 |
| `chatbox` | Chatbox | Chatbox | 本地数据库 | 会话级 | medium | 📖 已登记 | 本地 SQLite |
| `chatwise` | Chatwise | Chatwise | 本地数据库 | 会话级 | low | 📖 已登记 | macOS 本地库 |
| `cherry-studio` | Cherry Studio | Cherry | 本地数据库 | 会话级 | medium | 📖 已登记 | Electron + SQLite |
| `claude-desktop` | Claude Desktop | Anthropic | 本地数据库 | 会话级 | medium | 📖 已登记 | Electron 缓存 |
| `jan` | Jan | Jan | 本地数据库 | 会话级 | medium | 📖 已登记 | 本地库 |
| `lm-studio` | LM Studio | LM Studio | 本地数据库 | 会话级 | medium | 📖 已登记 | 本地聊天记录 |
| `librechat` | LibreChat | LibreChat | 本地数据库 | 会话级 | high | 📖 已登记 | 自托管 MongoDB/Postgres |
| `lobechat-desktop` | LobeChat Desktop | LobeHub | 本地数据库 | 会话级 | medium | 📖 已登记 | 本地库 |
| `msty` | Msty | Msty | 本地数据库 | 会话级 | low | 📖 已登记 | 本地库 |
| `nextchat` | NextChat | NextChat | 本地数据库 / 本地 JSON | 会话级 | medium | 📖 已登记 | 浏览器/桌面本地存储 |
| `open-webui` | Open WebUI | Open WebUI | 本地 SQLite | 会话级 | high | 📖 已登记 | 自托管 SQLite；可直接读库 |
| `typingmind` | TypingMind | TypingMind | 本地数据库 / 官方导出 | 会话级 | low | 📖 已登记 | 浏览器本地存储/导出 |
| `witsy` | Witsy | Witsy | 本地数据库 | 会话级 | low | 📖 已登记 | 本地库 |

## API / 网关日志（15）

| ID | 名称 | 厂商 | 抓取方式 | 增量 | 稳定性 | 状态 | 备注 |
|---|---|---|---|---|---|---|---|
| `anthropic-api` | Anthropic API | Anthropic | 官方 API / 本地日志 | 请求级 | high | 📖 已登记 | 使用日志/自己的代理日志 |
| `dashscope` | DashScope | 阿里 | 官方 API | 请求级 | medium | 📖 已登记 | 调用日志 |
| `deepseek-api` | DeepSeek API | 深度求索 | 官方 API | 请求级 | medium | 📖 已登记 | 调用日志 |
| `gemini-api` | Gemini API | Google | 官方 API / 本地日志 | 请求级 | high | 📖 已登记 | 自己的调用日志 |
| `litellm` | LiteLLM | LiteLLM | 本地日志 / 本地数据库 | 请求级 | high | 📖 已登记 | 自托管代理日志 |
| `minimax-api` | MiniMax API | MiniMax | 官方 API | 请求级 | medium | 📖 已登记 | 调用日志 |
| `moonshot-api` | Moonshot API | 月之暗面 | 官方 API | 请求级 | medium | 📖 已登记 | 调用日志 |
| `newapi` | NewAPI | NewAPI | 本地数据库 | 请求级 | medium | 📖 已登记 | 自托管日志库 |
| `oneapi` | OneAPI | OneAPI | 本地数据库 | 请求级 | medium | 📖 已登记 | 自托管日志库 |
| `openai-api` | OpenAI API | OpenAI | 官方 API / 本地日志 | 请求级 | high | 📖 已登记 | 仅 API 调用日志；不是网页聊天 |
| `openrouter` | OpenRouter | OpenRouter | 官方 API / 本地日志 | 请求级 | high | 📖 已登记 | 活动日志/自己的代理 |
| `siliconflow` | SiliconFlow | 硅基流动 | 官方 API | 请求级 | medium | 📖 已登记 | 调用日志 |
| `zhipu-api` | 智谱 API | 智谱 | 官方 API | 请求级 | medium | 📖 已登记 | 调用日志 |
| `volcengine-ark` | 火山方舟 | 字节 | 官方 API | 请求级 | medium | 📖 已登记 | 调用日志 |
| `qianfan` | 百度千帆 | 百度 | 官方 API | 请求级 | medium | 📖 已登记 | 调用日志 |

## 会议 / 语音转录（8）

| ID | 名称 | 厂商 | 抓取方式 | 增量 | 稳定性 | 状态 | 备注 |
|---|---|---|---|---|---|---|---|
| `fathom` | Fathom | Fathom | 官方导出 | 整包快照 | medium | 📖 已登记 | 导出 |
| `fireflies` | Fireflies.ai | Fireflies | 官方 API | 整包快照 | medium | 📖 已登记 | API 导出 |
| `granola` | Granola | Granola | 本地数据库 | 会话级 | low | 📖 已登记 | macOS 本地库 |
| `otter` | Otter.ai | Otter | 官方导出 | 整包快照 | medium | 📖 已登记 | 导出转录 |
| `tencent-meeting-ai` | 腾讯会议 AI 小助手 | 腾讯 | 官方导出 | 整包快照 | low | 📖 已登记 | 会议纪要导出 |
| `iflytek-hear` | 讯飞听见 | 科大讯飞 | 官方导出 | 整包快照 | medium | 📖 已登记 | 导出记录 |
| `tingwu` | 通义听悟 | 阿里 | 官方导出 | 整包快照 | medium | 📖 已登记 | 导出记录 |
| `feishu-minutes` | 飞书妙记 | 字节 | 官方导出 / 官方 API | 整包快照 | medium | 📖 已登记 | 导出妙记/API |

## IM / 客服（9）

| ID | 名称 | 厂商 | 抓取方式 | 增量 | 稳定性 | 状态 | 备注 |
|---|---|---|---|---|---|---|---|
| `discord` | Discord | Discord | 官方导出 | 整包快照 | high | 📖 已登记 | Data Package |
| `teams` | Microsoft Teams | Microsoft | 官方导出 | 整包快照 | medium | 📖 已登记 | eDiscovery |
| `slack` | Slack | Salesforce | 官方导出 | 整包快照 | high | 📖 已登记 | Workspace Export |
| `telegram` | Telegram | Telegram | 官方导出 | 整包快照 | high | 📖 已登记 | Desktop Export |
| `whatsapp` | WhatsApp | Meta | 官方导出 | 整包快照 | high | 📖 已登记 | Export chat |
| `wecom` | 企业微信 | 腾讯 | 官方导出 / GUI 自动化 | 整包快照 | medium | 📖 已登记 | 会话存档（需授权）/导出 |
| `wechat` | 微信 | 腾讯 | GUI 自动化 / 官方导出 | 整包快照 | low | 📖 已登记 | PC 备份/第三方工具；合规风险高，谨慎 |
| `dingtalk` | 钉钉 | 阿里 | 官方导出 / 官方 API | 整包快照 | medium | 📖 已登记 | 会话存档/导出 |
| `feishu` | 飞书 | 字节 | 官方导出 / 官方 API | 整包快照 | high | 📖 已登记 | 导出/开放平台 |

## 通用/兜底（5）

| ID | 名称 | 厂商 | 抓取方式 | 增量 | 稳定性 | 状态 | 备注 |
|---|---|---|---|---|---|---|---|
| `clipboard-history` | 剪贴板历史 | 各种 | 本地数据库 / GUI 自动化 | 整包快照 | medium | 📖 已登记 | Windows/macOS 剪贴板工具 |
| `screen-ocr` | 屏幕截图/OCR | 各种 | 剪贴板/OCR / GUI 自动化 | 手动 | medium | 📖 已登记 | 兜底方案：截图 + 视觉模型 |
| `manual` | 手动复制 | 任何 | 手动复制 / 剪贴板/OCR | 手动 | high | 📖 已登记 | 最后兜底；保留原始格式 |
| `browser-history` | 浏览器历史 | 各种 | 本地数据库 | 整包快照 | high | 📖 已登记 | History SQLite；非对话 |
| `email` | 邮件 | 各种 | 官方导出 | 整包快照 | high | 📖 已登记 | .eml/.mbox/邮箱导出 |

## 怎么新增一个渠道

1. 在 `channels.json` 里加一条（id 用小写连字符）
2. 按 `docs/ADAPTER-SPEC.md` 判断能否做成 adapter
3. 在 `docs/ACQUISITION-METHODS.md` 里补该平台的抓取路径
4. 跑 `python scripts/gen_catalog.py` 重新生成本页

