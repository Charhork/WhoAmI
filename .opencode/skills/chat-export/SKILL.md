---
name: 对话获取工具箱
description: 当用户说"收一下我的 AI 会话/本地历史/Claude Code/Codex/OpenCode 记录""导入 ChatGPT/Claude 导出""把各平台聊天都归档"时使用。统一处理本机会话、官方导出、网页抓取三类渠道。
---

# 对话获取工具箱（chatexport）

## 一句话

**一个档案库，三类渠道，多个小工具。** 所有渠道先归一成 `schema.md` 的消息模型，再走同一套分流。

工具目录：`99-meta/tools/chatexport/`

## 先判断渠道

| 用户说 | 渠道类 | 用什么 |
|---|---|---|
| "收一下 OpenCode/Claude Code/Codex 的记录" | A 本机 | `scan.py` → `ingest_local.py` |
| "我导出了 ChatGPT/Claude 的 zip" | B 官方导出 | 放 `00-inbox/chats/`，跑 importer（待接） |
| "拿豆包 / 同步豆包" | C 网页 | `web-sync` skill 抓取（2026-12-07 起）+ `doubao-export` skill 入库 |
| "Kimi/DeepSeek 的记录" | C 网页 | 照 `adapters/web/doubao.py` 新增适配器，走 `web-sync` skill（待接） |

## A. 本机会话（已可用）

```bash
# 统一 CLI
python 99-meta/tools/chatexport/chatexport.py scan
python 99-meta/tools/chatexport/chatexport.py channels

# 默认只处理最近 20 个；--all 全量
python 99-meta/tools/chatexport/chatexport.py ingest opencode --limit 20
python 99-meta/tools/chatexport/chatexport.py ingest claude-code --limit 5
python 99-meta/tools/chatexport/chatexport.py ingest codex --limit 5
python 99-meta/tools/chatexport/chatexport.py ingest opencode --session ses_xxx

# 强制全量
python ... ingest codex --limit 20 --full
```

产出：`00-inbox/chats/local/<channel>/<id>-<title>.md`
增量：`<id>-<title>-增量-YYYYMMDD-HHMM.md`（只含新消息）
状态：`99-meta/tools/chatexport/state.json`

**增量规则**：
- OpenCode：最后消息 ID；旧 ID 找不到 = 会话被重写 → 全量
- Claude Code / Codex：文件字节 offset；文件变短 → 全量
- 无变化直接跳过，不产生空文件

## B. 官方导出（已支持 ChatGPT / Claude）

```bash
python 99-meta/tools/chatexport/chatexport.py import chatgpt D:\exports\chatgpt.zip
python 99-meta/tools/chatexport/chatexport.py import claude  D:\exports\claude.zip
```

- 支持 `conversations.json`、ZIP、解压目录
- ChatGPT 是树：从 `current_node` 回溯，不会混入废弃分支
- Claude 是列表：读 `chat_messages`
- 产物：`00-inbox/chats/official/<platform>/`
- **下载监听**：`python ... chatexport.py watch`（监听 ~/Downloads，下载完自动入库；`--once` 只扫一次）
- 官方导出仍是"申请→邮件→下载"，无法零手动；全自动只能走私域 API，见 `docs/AUTOMATION.md`

**注意**：
- Codex 有 858MB / 303 会话，**不要一次全导**，先 `--limit 20`
- 官方导出是整包快照，按会话 ID 覆盖更新，不做消息级增量
- 导入的是原始材料，下一步按「知识入库分级」分流；本地技术会话大多属于"可复用知识"，个人信息少
- 工具输出（tool call/thinking）默认丢弃，只保留对话文本

## C. 网页抓取（豆包已上线）

豆包走 `web-sync` skill（直接操作正在用的浏览器）抓取、`doubao-export` skill 入库。其他平台在 `99-meta/tools/chatexport/adapters/web/` 照 `doubao.py` 新增适配器，**先确认用户真的在用该平台**再写。

## 归档与分流（所有渠道统一）

1. 原始 md 留在 `00-inbox/chats/<channel>/`
2. 按 AGENTS「知识入库分级」处理：个人信息 → 台账；可复用知识 → wiki；常识 → 跳过
3. 处理完原件移入 `90-archive/imported-chats/<channel>-YYYY-MM-DD/`
4. 更新 `INDEX.md`、`60-wiki/log.md`、当日 journal
5. git commit

## 开源复用原则

- 优先 CLI 调用（uvx/pip/npm），不复制代码
- 必须复制时保留 LICENSE，放 `99-meta/tools/chatexport/vendor/`
- 私有接口 adapter 只接在用的平台；单个失效不影响整体
- 一切只读原始数据、只写本项目、不上传

## 故障排查

| 现象 | 处理 |
|---|---|
| `opencode export` 输出解析失败 | 用 `strict=False` 解析；确认 stdout 没混入日志 |
| claude-code-log 首次很慢 | uvx 首次下载依赖，属正常 |
| Codex 会话没有用户消息 | 该会话可能只有系统事件；检查 `response_item/message` |
| 导入后重复 | 检查 `state.json` 的 `last_id`/`sig` 是否更新 |

## 渠道目录与开源边界（2026-11-23 自 AGENTS.md 迁入，原文未改）

## 对话获取工具箱（chatexport / skill: chat-export）

除豆包外，本系统还要收其他来源的对话。统一原则：**一个档案库、三类渠道、多个小工具**。

| 类 | 渠道 | 获取方式 | 工具 |
|---|---|---|---|
| A 本机 | OpenCode / Claude Code / Codex CLI | JSONL / SQLite / 官方 export | `chatexport.py ingest <channel>` |
| B 官方导出 | ChatGPT / Claude / Gemini | 导出 ZIP → 解析 `conversations.json` | `chatexport.py import chatgpt|claude <path>`；`chatexport.py watch` 监听下载目录自动导入 |
| C 网页抓取 | 豆包 / Kimi / DeepSeek / Grok | 浏览器扩展 adapter | 豆包已完成；其余待接 |

- 先盘点：`python 99-meta/tools/chatexport/chatexport.py scan`
- 渠道统计：`python ... chatexport.py channels`
- 渠道清单与实测数据：`99-meta/tools/chatexport/channels.md`
- 统一消息模型：`99-meta/tools/chatexport/docs/ADAPTER-SPEC.md`
- 状态：`99-meta/tools/chatexport/state.json`（按渠道去重）
- **增量**：OpenCode 按最后消息 ID；Claude Code / Codex 按文件字节 offset；首次导入或源文件被重写才全量；`--full` 强制全量
- **开源优先**：能 CLI 调用就不复制（Claude Code 用 `uvx claude-code-log`）；复制必须保留 LICENSE 放 `vendor/`
- Codex 体量大（858MB/303 会话），禁止一次全导，先 `--limit 20`

## 渠道目录与开源边界

- **渠道目录**：`99-meta/tools/chatexport/channels.json`（127 个工具/网页/客户端/API/会议/IM），人读版 `docs/CHANNEL-CATALOG.md`
- **抓取方式**：`docs/ACQUISITION-METHODS.md`（本地文件→官方导出→API→私域 API→扩展→DOM→GUI→OCR→手动，按稳定性排序）
- **新增渠道**：先在 channels.json 登记（id/类别/抓取方式/增量/稳定性）→ 再按 `docs/ADAPTER-SPEC.md` 实现或写文档
- **开源红线**：
  1. 本仓库含个人数据，**永远不能直接公开**
  2. 开源的是 `chatexport` 工具目录（新仓库、干净历史），不是 WhoAmI 数据
  3. 公开前移除：00-inbox、90-archive、state.json、health/finance/identity、真实会话、cookie/token
  4. 许可证建议 MIT（代码）+ CC BY 4.0（文档）；vendored MIT 保留声明
  5. 所有网页 adapter 标注"非官方、仅个人备份、可能违反 ToS、风险自负"
- 详细拆分与清理清单：`99-meta/tools/chatexport/docs/OPEN-SOURCE.md`
