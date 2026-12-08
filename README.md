<div align="center">

<img src="assets/logo.svg" alt="WhoAmI" width="88" />

# WhoAmI

**让 AI 更懂你。**

你的个人 Wiki，也是个人 AI 代理认识你、帮助你的长期记忆。

[![License: MIT](https://img.shields.io/badge/License-MIT-2ea44f.svg)](LICENSE)
![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white)
![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20beta-0078D6)

[快速开始](#快速开始) · [数据结构](#数据结构) · [平台支持](99-meta/tools/chatexport/docs/PLATFORMS.md) · [English](docs/README.en.md)

</div>

## WhoAmI 是什么

WhoAmI 是一套面向个人的 Wiki 和 AI 代理工作约定。你可以把日常聊天、随笔和已有资料交给代理，它按照目录和规则整理成一份持续更新的个人 Wiki：记录事实、偏好、决定、目标和经验，并尽可能保留来源、日期和置信度。

当你需要回顾或做选择时，代理可以检索这份 Wiki，结合你的记录回答，并标明依据；你也可以随时确认或纠正。比如：

- **认识自己**：「我最近在关注什么？」「过去遇到类似选择时，我考虑过什么？」
- **整理生活**：「把这段聊天里值得保留的信息整理一下。」
- **找回经验**：「我之前总结过哪些办法？」

个人 Wiki 是可读、可迁移的 Markdown 文件。使用时，需要另行准备能访问本地文件夹的 AI 软件，例如 Codex、OpenCode 或 Claude Code，并在该软件中配置可用的 AI 模型。WhoAmI 本身不包含 AI 软件或模型。回答依赖已有记录；没有依据时应留空或标注待确认。

## 快速开始

### Windows

1. 通过 GitHub 的 **Code → Download ZIP** 下载并解压，或用 Git 克隆仓库。使用个人数据时，建议另建一份私有副本。
2. 双击 `install.cmd`。它会检查 Python、升级所用 Python 的 pip、安装依赖并初始化目录；需要下载便携 Python 时会提示，也会提供可选的 OpenCode 安装。安装器会联网下载依赖，并可能将便携工具加入用户 PATH。
3. 打开你使用的 AI 软件，在其中打开 WhoAmI 文件夹，并按提示授予所需的文件读取、写入权限。

例如，**Codex** 用户在 Codex 中选择这个文件夹；**OpenCode** 用户可以双击 `打开 WhoAmI.cmd` 启动 OpenCode。这个脚本只启动 OpenCode，不会启动 Codex。

在 AI 软件的聊天框中输入：

> 请先阅读 AGENTS.md 和 99-meta/rules/first-run.md，帮我开始首次建档。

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
python 99-meta/tools/setup.py
```

macOS / Linux 上如果没有 `python` 命令，请使用 `python3`。也可以使用上面的 `sh install.sh` 创建虚拟环境。

打开 Codex、[OpenCode](https://opencode.ai/docs/)、Claude Code 等能访问本地文件夹的 AI 软件，在软件中选择此文件夹，再按上面的提示开始建档。普通网页聊天界面如果没有文件夹访问能力，不能直接按此方式维护本地档案。

### 先体验演示数据

以下命令将虚构示例复制到独立的 `00-inbox/demo/`；同名文件内容不同时会保留并提示。

```bash
python 99-meta/tools/demo.py
```

在 AI 软件中打开此文件夹后，说「请按演示模式导入演示数据」。演示模式要求只读取示例并写入 `60-wiki/self/DEMO-profile.md`，不写真实台账。体验完可运行 `python 99-meta/tools/demo.py --clean`；它只清理内容未变的已知示例，不删除演示画像。

## 数据结构

| 位置 | 用途 |
|---|---|
| `00-inbox/` | 接收原始材料与对话 |
| `10-journal/` | 只追加的日常记录 |
| `20-health/`、`30-life/` | 健康和生活台账 |
| `35-plans/`、`40-projects/` | 价值观、目标与进行中的事项 |
| `45-learning/`、`50-knowledge/`、`55-media/` | 学习、原始资料与阅读记录 |
| `60-wiki/` | 画像、决策、攻略和问答 |
| `99-meta/` | 规则与工具 |
| `app/` | 可选的本地设置界面代码 |

从 `INDEX.md` 查找记录；AI 的工作约定见 `AGENTS.md`。详见[架构说明](docs/ARCHITECTURE.md)。

AI 查询个人档案时按[分层检索规则](99-meta/rules/retrieval.md)工作：先查索引和当前状态，证据不足时扩大到笔记和聊天；查询原话、时间线或最新一次时直接深入。检索结果需要回查原文和时效，不能保证已找全。

本地全文检索（无需模型，不创建索引）：

```bash
python 99-meta/tools/search.py 关键词
python 99-meta/tools/search.py 关键词 --source codex --since 2026-01-01 --until 2026-12-31 --json
python 99-meta/tools/retrieve.py 跳槽 --question "我上次换工作时考虑过什么？" --alternate 离职
```

结果给出路径和行号，可通过 `--source` 匹配文件路径或开头的来源信息；`--date`、`--since`、`--until` 仅匹配路径、当前标题或匹配行中的日期文本，不自动判断事件时间。无日期的内容不会出现在日期筛选结果中。默认优先扫描 Wiki 和台账，仅搜索 Markdown / TXT，ZIP、图片和 PDF 等需先解析；结果只表示文字匹配，不表示内容已经确认。默认不搜索 `20-health/` 和 `30-life/identity/`，主动查询相关内容时可加 `--include-sensitive`；虚构示例和演示画像默认排除，演示时可加 `--include-demo`。其他目录的聊天原文也可能包含敏感信息。

`retrieve.py` 使用问题中的显式线索及关键词分层查找；自动模式无结果时扩大范围。有结果也需由 AI 核对并决定是否继续深入。`--alternate` 可指定其他关键词表达。需要最新目录时，运行 `python 99-meta/tools/directory_index.py --json`；它实时扫描，不自动修改 `INDEX.md` 的待办或人工内容。

### 可选：配置语义检索

默认不安装或启动 embedding 模型，也不下载模型或连接远程服务。可按需配置本地 Sentence Transformers 模型或兼容 OpenAI embeddings 接口的远程服务；本地的依赖与模型都由用户主动安装和下载。远程密钥放在 `api_key_env` 指定的环境变量中，不要写进配置文件。

如果希望用页面配置，可自行安装 Node.js 18 或更新版本，在项目目录运行 `node app/server.js`，打开终端给出的本机地址。页面可以保存模型配置、按需测试连接；普通使用无需 Node.js。详见[本地设置页](app/README.md)。

```bash
python 99-meta/tools/retrieve.py 跳槽 --question "我换工作时考虑过什么？" --semantic --allow-remote
```

示例适用于远程服务：`--allow-remote` 表示同意本次把问题和选中范围内新增或变更的文本段落发送给配置的服务，可能产生费用；配置本身不会触发上传。默认排除健康、身份和演示目录，其他聊天内容也可能敏感。只有用户当次明确同意时，AI 才能启用远程检索。本地检索不需要 `--allow-remote`。详细配置、用户主动下载、缓存及更新规则见[embedding 说明](99-meta/tools/EMBEDDING.md)。

项目级 skill 位于 `.agents/skills/`，包含建档与整理、对话导入、网页同步和图片读取流程。支持该目录的客户端（如 Codex 和 OpenCode）可在打开项目后使用这些 skill；如当前会话未识别，重新打开项目或启动新会话。

## 接入与隐私

支持导入 ChatGPT / Claude 官方导出和 OpenCode / Claude Code / Codex 本机会话；豆包可通过浏览器同步。其他渠道的状态和操作见[平台支持清单](99-meta/tools/chatexport/docs/PLATFORMS.md)。

项目本身不提供云端存储或遥测；如果 AI 软件使用远程模型，提交给模型的文件内容可能发送给相应服务商。请只导出自己的数据，并根据使用的软件、模型和权限设置评估隐私。

**公开仓库只适合存放代码和空模板。** 已被 Git 跟踪的模板即使后来被 `.gitignore` 匹配，修改后仍可能被提交；不要把填入个人资料的副本或其提交历史推送到公开仓库。详见[安全说明](.github/SECURITY.md)。

Git 用户可运行 `git config core.hooksPath .githooks` 启用提交前检查，阻止个人数据目录及索引的改动被意外提交。检查是辅助措施，不能代替审阅暂存内容；不要在个人档案所在仓库执行 `git push` 到公开仓库。

导入工具负责拆分对话，不会自行判断个人事实；由 AI 依照规则进行分类并由你确认。完成整理后，可用 `python 99-meta/tools/chatexport/chatexport.py archive chatgpt <原文件路径>` 保存原件副本，目录会自动创建，来源文件不会被删除。

首次建档会先生成候选清单供你确认；确认后才写入个人状态。导入前可加 `--dry-run` 预览，导入时逐会话显示处理结果。更多说明见[对话导出工具](99-meta/tools/chatexport/README.md)。

本地备份示例（备份文件包含个人资料，请保存在项目目录之外并妥善保管）：

```bash
python 99-meta/tools/backup.py create <项目外的新备份.zip>
python 99-meta/tools/backup.py verify <备份.zip>
python 99-meta/tools/backup.py restore <备份.zip> <尚不存在的目录>
```

备份包含个人数据目录、索引、规则、项目 skill 和导入状态，不包含工具代码、虚拟环境或浏览器登录态。恢复前先验证；恢复到新目录后，可将数据按需合并到新的项目副本。

## 项目文档

- [贡献指南](.github/CONTRIBUTING.md) · [安全问题报告](.github/SECURITY.md)
- [路线图](docs/ROADMAP.md) · [更新记录](docs/CHANGELOG.md) · [对话导出工具](99-meta/tools/chatexport/README.md)
- [MIT 许可证](LICENSE) · 文档 CC BY 4.0
