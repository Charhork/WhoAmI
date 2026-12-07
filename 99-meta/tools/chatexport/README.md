# chatexport · 统一对话获取工具箱

> 一个大工具箱，按"获取渠道"拆小工具；后面统一成同一种档案格式，再统一分流。
> 豆包只是其中一个小工具，不是特例。

## 文档入口

| 文档 | 内容 |
|---|---|
| `channels.json` | **127 个渠道**的机器可读目录（工具/网页/本地客户端/API/会议/IM） |
| `docs/CHANNEL-CATALOG.md` | 渠道目录（按类别，含抓取方式与状态） |
| `docs/ACQUISITION-METHODS.md` | 抓取方式全解：本地文件/官方导出/API/扩展/DOM/GUI/OCR |
| `docs/AUTOMATION.md` | 官方导出的自动化边界（手动/监听/私有 API/邮箱机器人） |
| `docs/ADAPTER-SPEC.md` | 新增 adapter 的接口规范、增量、测试要求 |
| `docs/OPEN-SOURCE.md` | **开源拆分方案**：哪些能公开、怎么清理、许可证 |

> ⚠️ 开源提醒：本工具目录可以独立成库；**不要**把 `00-inbox/`、`90-archive/`、`state.json`、真实导出一起公开。

## 一、渠道分类（先分类，再接工具）

| 类 | 特征 | 渠道 | 获取方式 | 状态 |
|---|---|---|---|---|
| **A. 本机会话** | 数据就在硬盘，无需登录/网络 | OpenCode、Claude Code、Codex CLI、Cursor、Cline、WorkBuddy… | 直接读 JSONL / SQLite / CLI export | ✅ 三个已实现；其余已登记 |
| **B. 官方导出** | 平台给整包，稳定但手动 | ChatGPT、Claude、Gemini、Perplexity、Poe… | 邮件/网页下载 ZIP → 导入器 | 待接 |
| **C. 网页无导出** | 只能登录后在页面内抓 | 豆包、Kimi、DeepSeek、Grok、元宝、通义… | 浏览器扩展 adapter | 豆包 ✅；其余待接 |
| **D. 本地客户端** | Electron/SQLite 本地库 | Cherry Studio、Chatbox、LobeChat、Open WebUI… | 读本地库 | 待接 |
| **E. API/网关** | 自己的调用日志 | OpenAI/Anthropic/OpenRouter/LiteLLM… | 官方 API/代理日志 | 待接 |
| **F. 会议/IM** | 转录、企业聊天 | Otter、飞书妙记、Slack、Teams… | 官方导出/API | 待接 |

**完整 127 个渠道见 `channels.json` / `docs/CHANNEL-CATALOG.md`；新增渠道先登记再实现。**

详细清单、路径、体积、日期范围见 `channels.md`；本机扫描结果见 `99-meta/reports/chatexport-scan.md`。

## 二、统一处理（所有渠道共用）

```
原始获取（adapter/importer）
        ↓  统一消息模型（schema.md）
   归一化 + 去重 + 状态
        ↓
00-inbox/chats/<channel>/      ← 原始落盘
        ↓
三级分流（个人信息 / 可复用知识 / 常识）
        ↓
10-journal / 20-health / 30-life / 60-wiki
        ↓
90-archive/imported-chats/<channel>-YYYY-MM-DD/   ← 原件归档
```

状态文件：`state.json`，按渠道记录每个会话的增量基线：
- OpenCode：`last_id`（最后一条消息 ID）+ `time_updated`
- Claude Code / Codex：`offset`（文件字节偏移）+ `sig`（mtime+size）
重复运行只处理有变化的会话；有新增时输出 `-增量-YYYYMMDD-HHMM.md`，不覆盖旧文件；`--full` 可强制全量。

## 三、使用

```bash
# 统一 CLI（推荐）
python chatexport.py scan                 # 盘点本机渠道
python chatexport.py channels             # 渠道目录统计
python chatexport.py ingest opencode --limit 20
python chatexport.py ingest claude-code --limit 5
python chatexport.py ingest codex --limit 5
python chatexport.py ingest opencode --session ses_xxx
python chatexport.py ingest codex --all --full

# 官方导出（ChatGPT / Claude 的 conversations.json 或 ZIP）
python chatexport.py import chatgpt D:\exports\chatgpt.zip
python chatexport.py import claude  D:\exports\claude.zip

# 下载监听：导出文件下载后自动入库
python chatexport.py watch
python chatexport.py watch --once
```

旧入口 `ingest_local.py` 仍可用，但只是转发到新 CLI。
增量：`<id>-<title>-增量-YYYYMMDD-HHMM.md`（只含新增消息）
强制全量：加 `--full`

## 增量逻辑

| 渠道 | 基线 | 判断 |
|---|---|---|
| OpenCode | 最后消息 ID + DB `time_updated` | 找到旧 ID → 只取之后的；找不到（会话被重写）→ 全量 |
| Claude Code | 文件字节 `offset` + mtime/size | 从 offset 读新行；文件变短（重写）→ 全量 |
| Codex | 同上 | 同上 |

首次导入 / 源文件被重写 / `--full` → 全量。

## 四、开源复用策略（2026-11-05 定）

**优先用现成的，别重复造轮子；只自己写"归一化 + 状态 + 分流"。**

| 渠道 | 复用什么 | 许可证 | 集成方式 |
|---|---|---|---|
| Claude Code | [claude-code-log](https://github.com/daaain/claude-code-log) | MIT | `uvx` 调用（不复制代码） |
| Codex | 自写 JSONL 解析（格式简单） | - | 内置 `ingest_local.py` |
| OpenCode | 官方 `opencode export` | - | 内置调用 |
| Kimi/DeepSeek/Grok | [ai-chat-exporter](https://github.com/wanda1416/ai-chat-exporter) 的 adapter 逻辑 | MIT | 参考/移植，保留 LICENSE |
| ChatGPT/Claude/Gemini | 官方导出 + 自写 importer | - | 解析 `conversations.json` |

原则：
1. **能调用就不复制**（uvx/pip/npm），降维护成本
2. **必须复制时**：保留 LICENSE 与版权头，放进 `vendor/<project>/`
3. **私有接口类**（网页 adapter）：只接真正在用的平台，单个失效不影响整体
4. 所有工具只读原始数据、只写本项目目录、不联网上传

## 五、目录

```
chatexport/
├── chatexport.py      统一 CLI（scan / channels / ingest / import）
├── scan.py            本机渠道扫描（结果 → 99-meta/reports/chatexport-scan.md）
├── ingest_local.py    本地渠道导入（opencode / claude-code / codex）
├── adapters/          渠道 adapter（含 local/）
├── core/              统一消息模型、writer、watch
├── docs/              adapter 规范、抓取方式、自动化、开源清单
├── fixtures/          合成测试样本（不含真实对话）
├── scripts/           gen_catalog.py 等辅助脚本
├── channels.json      127 渠道目录
├── channels.md        人读版渠道清单
├── schema.md          统一消息模型
└── state.json         增量状态（运行后生成）
```
