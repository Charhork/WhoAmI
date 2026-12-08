<div align="center">

<img src="assets/logo.svg" alt="WhoAmI" width="88" />

# WhoAmI

**让 AI 更懂你。**

你的个人 Wiki，也是个人 AI 代理认识你、帮助你的长期记忆。

[![License: MIT](https://img.shields.io/badge/License-MIT-2ea44f.svg)](LICENSE)
![Node.js](https://img.shields.io/badge/Node.js-22.19%2B-339933?logo=nodedotjs&logoColor=white)
![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20beta-0078D6)

[快速开始](#快速开始) · [数据结构](#数据结构) · [平台支持](system/tools/chatexport/docs/PLATFORMS.md) · [English](docs/README.en.md)

</div>

## WhoAmI 是什么

WhoAmI 是一套面向个人的 Wiki 和 AI 代理工作约定。你可以把日常聊天、随笔和已有资料交给代理，它按照目录和规则整理成一份持续更新的个人 Wiki：记录事实、偏好、决定、目标和经验，并尽可能保留来源、日期和置信度。

当你需要回顾或做选择时，代理可以检索这份 Wiki，结合你的记录回答，并标明依据；你也可以随时确认或纠正。比如：

- **认识自己**：「我最近在关注什么？」「过去遇到类似选择时，我考虑过什么？」
- **整理生活**：「把这段聊天里值得保留的信息整理一下。」
- **找回经验**：「我之前总结过哪些办法？」

个人 Wiki 是可读、可迁移的 Markdown 文件。你可以使用 Codex、OpenCode 或 Claude Code 等能访问本地文件夹的 AI 软件维护档案；也可以选择安装本项目的 Pi 终端扩展。WhoAmI 不包含模型；回答依赖已有记录，没有依据时应留空或标注待确认。

## 快速开始

下载或克隆项目后，在 Codex、OpenCode、Claude Code 等支持本地文件的 AI 软件中打开这个文件夹，输入：

> 请先阅读 AGENTS.md 和 system/rules/first-run.md，帮我开始首次建档。

已有档案的用户请看[更新已有档案](#更新已有档案)，不需要重新建档。

直接使用档案不需要安装 Pi 或 Node。按需使用下方 Node 工具；网页同步和部分旧工具目前仍需 Python，正在迁移。

新对话不会自动带上之前的聊天，但档案仍保存在文件夹中。打开同一个 WhoAmI 文件夹并允许 AI 访问本地文件后，AI 应先了解非敏感的个人概要，随着话题查询相关记录，不需要使用特定问法。它无法访问档案时，请检查打开的是否是存放档案的文件夹以及软件的文件访问权限。使用远程模型时，提供给模型的内容可能发送给模型服务商。

### 可选：Pi 终端助手

先将项目下载或克隆到本机，并安装 Node.js 22.19 或更新版本（包含 npm）。在项目文件夹中：

- **Windows**：双击 `whoami.cmd`。
- **macOS**：双击 `whoami.command`；如果提示没有执行权限，在终端运行 `chmod +x whoami.command` 后再打开。
- **Linux**：在终端运行 `sh whoami.command`。

也可以在项目目录的终端运行 `npm start`。

首次启动会自动安装 Node 和 Pi 依赖，并引导填写模型的完整 Chat Completions 接口地址、模型名称和 API 密钥。密钥输入不会显示，以明文保存在 Git 忽略的本机文件中，不要分享该文件；已有配置或 `WHOAMI_CHAT_ENDPOINT`、`WHOAMI_CHAT_MODEL`、`WHOAMI_CHAT_API_KEY` 环境变量仍可使用。WhoAmI 不提供模型或 API 密钥；远程模型会接收确认发送的内容，可能产生费用。

以后再次打开启动文件即可进入对话；输入 `/` 查看命令：`/model` 设置聊天模型，`/name` 修改界面显示名称，`/embedding` 配置语义检索并更新索引。修改名称不会重命名文件夹。

首次聊天时可以选择直接聊，或导入以前的对话。输入 `/import` 可查看入口；ChatGPT 和 Claude 可打开官方网页申请导出，下载 ZIP 后放到 `data/00-inbox/chats/`，再告诉助手导入。本机 Codex、Claude Code、OpenCode 对话也可以按需导入。

终端界面支持多行输入、滚动和流式回复：Enter 发送，Shift+Enter 或 Ctrl+J 换行，PageUp / PageDown 滚动，Ctrl+C 中断或退出。使用远程聊天模型时，首次发送前可选择本次允许或始终允许；后者只对当前接口和模型生效，并保存于本机。可用 `/permissions` 查看或取消。聊天上下文及按需读取的档案会发送给所选模型；远程 embedding 和档案写入仍遵循各自的确认规则。对话默认不保存；使用 `npm start -- --save` 保存到 Git 忽略的 `system/pi-sessions/`，使用 `npm start -- --resume` 继续最近的会话。`/demo` 进入隔离的演示模式，`/normal` 返回；`/sensitive 问题` 明确允许本轮查询健康或身份资料，`/semantic 问题` 明确启用语义检索。写入状态或画像前需要确认内容。

Pi 终端助手提供受限档案工具，可在确认后导入收集箱中的 ChatGPT / Claude 官方导出或本机会话。网页同步还未接入 Pi。项目的日常工作流可按需读取，但涉及尚未迁移的命令需要使用原有工具。

### 安装可选工具

安装 Node.js 22.19 或更新版本后，Windows 可运行 `install.cmd`，macOS / Linux 可运行 `sh install.sh`；也可以在项目目录执行 `npm ci` 和 `node bin/whoami.js setup`。这会安装 Node 工具依赖并补齐目录，不会安装 Pi。Pi 需要按上面的步骤单独安装。

豆包网页同步和旧版深度整理工具尚需 Python 3.9 及其依赖；需要时可自行创建虚拟环境并安装 `requirements.txt`。网页同步的 macOS 浏览器适配尚未实机验证。

### 先体验演示数据

以下命令将虚构示例复制到独立的 `data/00-inbox/demo/`；同名文件内容不同时会保留并提示。

```bash
node bin/whoami.js demo
```

在 AI 软件中打开此文件夹后，说「请按演示模式导入演示数据」。演示模式要求只读取示例并写入 `data/60-wiki/self/DEMO-profile.md`，不写真实台账。体验完可运行 `node bin/whoami.js demo --clean`；它只清理内容未变的已知示例，不删除演示画像。

### 更新已有档案

更新前先把整个项目文件夹完整复制到项目外的新位置，包含隐藏文件、个人档案、本机配置和 Git 信息，并确认备份可读取。部分档案模板已被 Git 跟踪，`.gitignore` 不能保护它们免受更新冲突或意外提交；不要直接覆盖个人内容。

可以在原档案文件夹中对 AI 说：

> 请帮我在当前目录把 WhoAmI 更新到最新公开版本。先读取最新版的 AGENTS.md、system/rules/update-existing.md、docs/CHANGELOG.md 和适用的 docs/migrations/ 说明；如果本地还没有，从公开仓库只读获取。先备份，再同步代码、规则和目录结构，并根据版本变化主动迁移文件格式和检查结果。以我的个人文件为主要依据；遇到文件冲突请保留双方并集中询问我，其他能确定的步骤直接完成。保留原件和导入进度，不要重新建档或上传个人内容。

如旧版本还没有这份规则，请先从最新版公开仓库读取该规则；不要让 AI 为此覆盖已有档案。更新和迁移的具体步骤、冲突处理与备份范围见[更新规则](system/rules/update-existing.md)。只使用文档也可以按规则手动更新，Node 和 Pi 均为可选。

也可以在内置 Pi 终端助手中说「更新 WhoAmI」。它会检查 Git 上游，备份后快进无冲突的项目更新；文件冲突会停止并询问，不会覆盖个人文件。涉及档案模板或迁移说明、本地分支分叉或其他无法安全处理的情况时，它会停止并说明，可交给 Codex 等具备 Git 和文件操作能力的 AI 处理。工具不检查已有档案迁移进度。更新后需重启 Pi；如果依赖清单有变化，还需按安装说明更新依赖。

### 从旧版迁移

如果旧版的编号档案目录或 `99-meta/` 位于项目根目录，先备份，再运行 `node bin/whoami.js migrate` 预览；检查后运行 `node bin/whoami.js migrate --apply`，将档案复制到 `data/`，本机配置、导入状态、日志和报告复制到 `system/`。工具保留原文件，相同文件跳过，不覆盖内容不同的同名文件；遇到冲突时 AI 保留双方并询问用户。浏览器登录态不会由工具复制，网页同步可能需要重新登录。旧记录中的路径或链接不会由工具自动改写，定时任务、自定义脚本和其他程序中的旧路径也需要核对，避免新旧目录同时被写入。旧备份仍可验证和恢复，恢复后也可用此工具迁移。

## 数据结构

| 位置 | 用途 |
|---|---|
| `data/00-inbox/` | 接收原始材料与对话 |
| `data/10-journal/` | 只追加的日常记录 |
| `data/20-health/`、`data/30-life/` | 健康和生活台账 |
| `data/35-plans/`、`data/40-projects/` | 价值观、目标与进行中的事项 |
| `data/45-learning/`、`data/50-knowledge/`、`data/55-media/` | 学习、原始资料与阅读记录 |
| `data/60-wiki/` | 画像、决策、攻略和问答 |
| `system/` | 规则与工具 |
| `extensions/pi/` | 可选的 Pi 终端助手 |

从 `INDEX.md` 查找记录；AI 的工作约定见 `AGENTS.md`。详见[架构说明](docs/ARCHITECTURE.md)。

AI 查询个人档案时按[分层检索规则](system/rules/retrieval.md)工作：先查索引和当前状态，证据不足时扩大到笔记和聊天；查询原话、时间线或最新一次时直接深入。检索结果需要回查原文和时效，不能保证已找全。

本地全文检索（无需模型，不创建索引）：

```bash
python system/tools/search.py 关键词
python system/tools/search.py 关键词 --source codex --since 2026-01-01 --until 2026-12-31 --json
python system/tools/retrieve.py 跳槽 --question "我上次换工作时考虑过什么？" --alternate 离职
```

结果给出路径和行号，可通过 `--source` 匹配文件路径或开头的来源信息；`--date`、`--since`、`--until` 仅匹配路径、当前标题或匹配行中的日期文本，不自动判断事件时间。无日期的内容不会出现在日期筛选结果中。默认优先扫描 Wiki 和台账，仅搜索 Markdown / TXT，ZIP、图片和 PDF 等需先解析；结果只表示文字匹配，不表示内容已经确认。默认不搜索 `data/20-health/` 和 `data/30-life/identity/`，主动查询相关内容时可加 `--include-sensitive`；虚构示例和演示画像默认排除，演示时可加 `--include-demo`。其他目录的聊天原文也可能包含敏感信息。

`retrieve.py` 使用问题中的显式线索及关键词分层查找；自动模式无结果时扩大范围。有结果也需由 AI 核对并决定是否继续深入。`--alternate` 可指定其他关键词表达。需要最新目录时，运行 `python system/tools/directory_index.py --json`；它实时扫描，不自动修改 `INDEX.md` 的待办或人工内容。

### 可选：配置语义检索

在终端助手中可用 `/embedding` 配置、更新或重建索引。也可复制 `system/embedding.example.json` 为 `system/embedding.json`，填写 OpenAI 兼容 embedding 接口和模型；本机服务可使用 HTTP，远程服务使用 HTTPS。密钥可放在配置指定的环境变量中，或通过终端助手保存在本机。Node 版使用 Node 自带的 SQLite（Node 22 可能提示实验性警告），和旧版同模型同配置的向量缓存兼容。

```bash
node bin/whoami.js semantic status
node bin/whoami.js semantic index --allow-remote
node bin/whoami.js semantic search "我换工作时考虑过什么" --allow-remote
```

本机 embedding 服务不需要 `--allow-remote`。远程建索引会发送新增或修改的段落，查询会发送问题；`--allow-remote` 表示本次同意发送。健康、身份和演示目录不参与索引。改模型或同名模型版本后应修改 `revision`；搜索只使用已建索引，内容变化后需再次更新。Node 版暂不直接加载 Sentence Transformers 模型，可通过本机兼容服务使用。

默认不安装或启动 embedding 模型，也不下载模型或连接远程服务。可按需配置本地 Sentence Transformers 模型或兼容 OpenAI embeddings 接口的远程服务；本地的依赖与模型都由用户主动安装和下载。远程密钥放在 `api_key_env` 指定的环境变量中，不要写进配置文件。

```bash
python system/tools/retrieve.py 跳槽 --question "我换工作时考虑过什么？" --semantic --allow-remote
```

示例适用于远程服务：`--allow-remote` 表示同意本次把问题和选中范围内新增或变更的文本段落发送给配置的服务，可能产生费用；配置本身不会触发上传。默认排除健康、身份和演示目录，其他聊天内容也可能敏感。只有用户当次明确同意时，AI 才能启用远程检索。本地检索不需要 `--allow-remote`。详细配置、用户主动下载、缓存及更新规则见[embedding 说明](system/tools/EMBEDDING.md)。

项目级 skill 位于 `.agents/skills/`，包含建档与整理、对话导入、网页同步和图片读取流程。支持该目录的客户端（如 Codex 和 OpenCode）可在打开项目后使用这些 skill；如当前会话未识别，重新打开项目或启动新会话。

## 接入与隐私

ChatGPT / Claude 官方导出可使用 Node 导入（需要先在根目录运行 `npm install`）：

```bash
node bin/whoami.js import chatgpt <导出文件> --dry-run
node bin/whoami.js import chatgpt <导出文件>
node bin/whoami.js import claude <导出文件>
```

Node 版支持 ZIP、JSON 和解压目录，保留来源标记并避免覆盖，官方导出暂不更新旧版 Python 的导入状态；ZIP 中的 `conversations.json` 限制为 256 MiB。本机会话可用以下命令导入，默认最近 20 个，`--all` 处理全部：

```bash
node bin/whoami.js scan
node bin/whoami.js ingest codex --dry-run
node bin/whoami.js ingest codex
node bin/whoami.js ingest claude-code
node bin/whoami.js ingest opencode
```

本机会话会读取旧版导入游标，并将新进度写入 Git 忽略的 `system/local-import-state.json`；不覆盖原始会话。新进度不会写回旧版状态，因此不要交替使用新旧导入器处理同一来源，以免重复导入。Node 版 OpenCode 导入目前支持 `session_v2` / `session_message` 数据库，旧数据库的 CLI 兜底仍需旧版工具。豆包网页同步目前仍使用旧版 Python 工具。其他渠道的状态和操作见[平台支持清单](system/tools/chatexport/docs/PLATFORMS.md)。

项目本身不提供云端存储或遥测；如果 AI 软件使用远程模型，提交给模型的文件内容可能发送给相应服务商。请只导出自己的数据，并根据使用的软件、模型和权限设置评估隐私。

**公开仓库只适合存放代码和空模板。** 已被 Git 跟踪的模板即使后来被 `.gitignore` 匹配，修改后仍可能被提交；不要把填入个人资料的副本或其提交历史推送到公开仓库。详见[安全说明](.github/SECURITY.md)。

安装 Node 后，Git 用户可运行 `git config core.hooksPath .githooks` 启用提交前检查，阻止个人数据目录及索引的改动被意外提交。启用前先检查是否已有 hooks 配置。检查是辅助措施，不能代替审阅暂存内容；不要在个人档案所在仓库执行 `git push` 到公开仓库。

导入工具负责拆分对话，不会自行判断个人事实；由 AI 依照规则进行分类并由你确认。完成整理后，可用 `node bin/whoami.js archive chatgpt <原文件路径>` 保存原件副本，目录会自动创建，来源文件不会被删除。

首次建档会先生成候选清单供你确认；确认后才写入个人状态。导入前可加 `--dry-run` 预览，导入时逐会话显示处理结果。更多说明见[对话导出工具](system/tools/chatexport/README.md)。

本地备份示例（备份文件包含个人资料，请保存在项目目录之外并妥善保管）：

```bash
## Node 备份需要先在项目根目录运行 npm install
node bin/whoami.js backup create <项目外的新备份.zip>
node bin/whoami.js backup verify <备份.zip>
node bin/whoami.js backup restore <备份.zip> <尚不存在的目录>

# 旧版 Python 工具仍可用
python system/tools/backup.py create <项目外的新备份.zip>
python system/tools/backup.py verify <备份.zip>
python system/tools/backup.py restore <备份.zip> <尚不存在的目录>
```

备份包含个人数据目录、索引、规则、项目 skill、部分本机配置和导入状态；Node 版还包含可选保存的 Pi 会话。不包含聊天模型配置 `system/chat-model.json`、聊天密钥 `system/chat-secret.json`、embedding 密钥 `system/embedding-secret.json`、本机模型授权 `system/.cli-auth.json`、工具代码、虚拟环境或浏览器登录态。恢复到新目录后，可将数据按需合并到新的项目副本。

## 项目文档

- [贡献指南](.github/CONTRIBUTING.md) · [安全问题报告](.github/SECURITY.md)
- [路线图](docs/ROADMAP.md) · [更新记录](docs/CHANGELOG.md) · [对话导出工具](system/tools/chatexport/README.md)
- [MIT 许可证](LICENSE) · 文档 CC BY 4.0
