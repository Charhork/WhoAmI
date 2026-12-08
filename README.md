<div align="center">

<img src="assets/logo.svg" alt="WhoAmI" width="88" />

# WhoAmI

**让 AI 更懂你。**

你的个人 Wiki，也是个人 AI 代理认识你、帮助你的长期记忆。

[![License: MIT](https://img.shields.io/badge/License-MIT-2ea44f.svg)](LICENSE)
![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white)
![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20beta-0078D6)

[快速开始](#快速开始) · [数据结构](#数据结构) · [平台支持](system/tools/chatexport/docs/PLATFORMS.md) · [English](docs/README.en.md)

</div>

## WhoAmI 是什么

WhoAmI 是一套面向个人的 Wiki 和 AI 代理工作约定。你可以把日常聊天、随笔和已有资料交给代理，它按照目录和规则整理成一份持续更新的个人 Wiki：记录事实、偏好、决定、目标和经验，并尽可能保留来源、日期和置信度。

当你需要回顾或做选择时，代理可以检索这份 Wiki，结合你的记录回答，并标明依据；你也可以随时确认或纠正。比如：

- **认识自己**：「我最近在关注什么？」「过去遇到类似选择时，我考虑过什么？」
- **整理生活**：「把这段聊天里值得保留的信息整理一下。」
- **找回经验**：「我之前总结过哪些办法？」

个人 Wiki 是可读、可迁移的 Markdown 文件。你可以用本项目的本地网页检索问答，也可以使用 Codex、OpenCode 或 Claude Code 等能访问本地文件夹的 AI 软件维护档案。WhoAmI 不包含模型；回答依赖已有记录，没有依据时应留空或标注待确认。

## 网页问答

准备 Node.js 18+ 和 Python 3.9+ 后，Windows 双击根目录的 `打开个人问答.cmd`，macOS 双击 `打开个人问答.command`；浏览器会打开本地页面，关闭启动窗口或按 Ctrl+C 可停止服务。macOS 如果下载方式未保留执行权限，先在项目目录运行 `chmod +x '打开个人问答.command'`。如遇系统对下载文件的打开提示，请按系统提示处理。macOS 启动脚本尚未实机验证。

页面左侧的「聊天模型」用于配置兼容 OpenAI Chat Completions 格式的接口地址、模型名和密钥；密钥可保存在被 Git 忽略的本机文件，也可使用环境变量。「语义检索」是独立配置。发送问题后，模型规划检索，本地关键词查找相关档案，再把问题、匹配片段及最近对话发给所配置的模型；可能按需将问题前 128 字发往 DeepSeek 搜索服务，产生费用。回答可查看来源，检索不保证找全。对话仅保留在当前页面中，不自动修改档案。

详见[网页使用说明](app/README.md)。也可继续用下方方式在 AI 软件中建档和维护个人 Wiki。

## 快速开始

### Windows

1. 通过 GitHub 的 **Code → Download ZIP** 下载并解压，或用 Git 克隆仓库。使用个人数据时，建议另建一份私有副本。
2. 安装 Python 3.9 或更新版本，然后双击 `install.cmd`。它会在项目内创建 `.venv`，联网安装依赖并初始化目录，不会安装 AI 软件或修改 PATH。
3. 打开你使用的 AI 软件，在其中打开 WhoAmI 文件夹，并按提示授予所需的文件读取、写入权限。

在 Windows 终端手动运行下文的 Python 工具时，将命令里的 `python` 替换为 `.venv\Scripts\python.exe`，或先激活项目的虚拟环境。

例如，在 Codex 或 OpenCode 中选择这个文件夹。

在 AI 软件的聊天框中输入：

> 请先阅读 AGENTS.md 和 system/rules/first-run.md，帮我开始首次建档。

也可以说「开始」；具体如何打开文件夹、配置模型和授权，取决于你使用的 AI 软件。

### macOS

1. 下载并解压项目，或使用 Git 克隆；建议将个人档案保存在单独的私有副本中。
2. 安装 Python 3.9 或更新版本。在终端进入项目目录，运行：

```bash
sh install.sh
```

安装脚本会联网安装依赖到项目的 `.venv` 虚拟环境，然后初始化目录。以后运行项目工具时，使用 `.venv/bin/python`，或先执行 `source .venv/bin/activate`。在 Codex、OpenCode 或 Claude Code 中打开此文件夹，按上面的提示建档。

Mac 的基础档案与对话导入使用跨平台实现；网页同步的 macOS 浏览器适配尚未经过实机验证，遇到问题可先使用官方导出或手动投放文件。

### 手动安装（Windows / macOS / Linux）

需要 Python 3.9 或更新版本：

```bash
python -m pip install -r requirements.txt
python system/tools/setup.py
```

macOS / Linux 上如果没有 `python` 命令，请使用 `python3`。也可以使用上面的 `sh install.sh` 创建虚拟环境。

打开 Codex、[OpenCode](https://opencode.ai/docs/)、Claude Code 等能访问本地文件夹的 AI 软件，在软件中选择此文件夹，再按上面的提示开始建档。普通网页聊天界面如果没有文件夹访问能力，不能直接按此方式维护本地档案。

### 先体验演示数据

以下命令将虚构示例复制到独立的 `data/00-inbox/demo/`；同名文件内容不同时会保留并提示。

```bash
python system/tools/demo.py
```

在 AI 软件中打开此文件夹后，说「请按演示模式导入演示数据」。演示模式要求只读取示例并写入 `data/60-wiki/self/DEMO-profile.md`，不写真实台账。体验完可运行 `python system/tools/demo.py --clean`；它只清理内容未变的已知示例，不删除演示画像。

### 从旧版迁移

如果旧版的编号档案目录或 `99-meta/` 位于项目根目录，先备份，再运行 `python system/tools/migrate_data.py` 预览；确认后运行 `python system/tools/migrate_data.py --apply`，将档案复制到 `data/`，本机配置、导入状态、日志和报告复制到 `system/`。原文件会保留，相同文件跳过，内容不同的同名文件不会覆盖，需手动处理冲突。浏览器登录态不会复制，网页同步可能需要重新登录。旧记录中的路径或链接不会自动改写，核对后再自行处理旧目录。旧备份仍可验证和恢复，恢复后也可用此工具迁移。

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
| `app/` | 可选的本地问答与设置界面代码 |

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

默认不安装或启动 embedding 模型，也不下载模型或连接远程服务。可按需配置本地 Sentence Transformers 模型或兼容 OpenAI embeddings 接口的远程服务；本地的依赖与模型都由用户主动安装和下载。远程密钥放在 `api_key_env` 指定的环境变量中，不要写进配置文件。

如果希望用页面配置，可双击问答启动入口，或者在项目目录运行 `node app/server.js` 后打开终端给出的本机地址。页面可以保存 embedding 配置并按需测试连接；网页问答当前不使用该语义检索配置。详见[网页使用说明](app/README.md)。

```bash
python system/tools/retrieve.py 跳槽 --question "我换工作时考虑过什么？" --semantic --allow-remote
```

示例适用于远程服务：`--allow-remote` 表示同意本次把问题和选中范围内新增或变更的文本段落发送给配置的服务，可能产生费用；配置本身不会触发上传。默认排除健康、身份和演示目录，其他聊天内容也可能敏感。只有用户当次明确同意时，AI 才能启用远程检索。本地检索不需要 `--allow-remote`。详细配置、用户主动下载、缓存及更新规则见[embedding 说明](system/tools/EMBEDDING.md)。

项目级 skill 位于 `.agents/skills/`，包含建档与整理、对话导入、网页同步和图片读取流程。支持该目录的客户端（如 Codex 和 OpenCode）可在打开项目后使用这些 skill；如当前会话未识别，重新打开项目或启动新会话。

## 接入与隐私

支持导入 ChatGPT / Claude 官方导出和 OpenCode / Claude Code / Codex 本机会话；豆包可通过浏览器同步。其他渠道的状态和操作见[平台支持清单](system/tools/chatexport/docs/PLATFORMS.md)。

项目本身不提供云端存储或遥测；如果 AI 软件使用远程模型，提交给模型的文件内容可能发送给相应服务商。请只导出自己的数据，并根据使用的软件、模型和权限设置评估隐私。

**公开仓库只适合存放代码和空模板。** 已被 Git 跟踪的模板即使后来被 `.gitignore` 匹配，修改后仍可能被提交；不要把填入个人资料的副本或其提交历史推送到公开仓库。详见[安全说明](.github/SECURITY.md)。

Git 用户可运行 `git config core.hooksPath .githooks` 启用提交前检查，阻止个人数据目录及索引的改动被意外提交。检查是辅助措施，不能代替审阅暂存内容；不要在个人档案所在仓库执行 `git push` 到公开仓库。

导入工具负责拆分对话，不会自行判断个人事实；由 AI 依照规则进行分类并由你确认。完成整理后，可用 `python system/tools/chatexport/chatexport.py archive chatgpt <原文件路径>` 保存原件副本，目录会自动创建，来源文件不会被删除。

首次建档会先生成候选清单供你确认；确认后才写入个人状态。导入前可加 `--dry-run` 预览，导入时逐会话显示处理结果。更多说明见[对话导出工具](system/tools/chatexport/README.md)。

本地备份示例（备份文件包含个人资料，请保存在项目目录之外并妥善保管）：

```bash
python system/tools/backup.py create <项目外的新备份.zip>
python system/tools/backup.py verify <备份.zip>
python system/tools/backup.py restore <备份.zip> <尚不存在的目录>
```

备份包含个人数据目录、索引、规则、项目 skill、部分本机配置和导入状态。不包含网页聊天模型配置 `system/chat-model.json`、聊天 API 密钥 `system/chat-secret.json`、工具代码、虚拟环境或浏览器登录态；恢复后需重新配置网页聊天模型和密钥。恢复前先验证；恢复到新目录后，可将数据按需合并到新的项目副本。

## 项目文档

- [贡献指南](.github/CONTRIBUTING.md) · [安全问题报告](.github/SECURITY.md)
- [路线图](docs/ROADMAP.md) · [更新记录](docs/CHANGELOG.md) · [对话导出工具](system/tools/chatexport/README.md)
- [MIT 许可证](LICENSE) · 文档 CC BY 4.0
