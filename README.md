<div align="center">

<img src="assets/logo.svg" alt="WhoAmI" width="88" />

# WhoAmI

**让每一个 AI 都认识你。**

你的个人 Wiki，也是个人 AI 代理认识你、帮助你的长期记忆。

[![License: MIT](https://img.shields.io/badge/License-MIT-2ea44f.svg)](LICENSE)
![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white)
![Platform](https://img.shields.io/badge/Platform-Windows%20beta-0078D6?logo=windows)

[快速开始](#快速开始) · [数据结构](#数据结构) · [平台支持](99-meta/tools/chatexport/docs/PLATFORMS.md) · [English](docs/README.en.md)

</div>

## WhoAmI 是什么

WhoAmI 是一套面向个人的 Wiki 和 AI 代理工作约定。你可以把日常聊天、随笔和已有资料交给代理，它按照目录和规则整理成一份持续更新的个人 Wiki：记录事实、偏好、决定、目标和经验，并尽可能保留来源、日期和置信度。

当你需要回顾或做选择时，代理可以检索这份 Wiki，结合你的记录回答，并标明依据；你也可以随时确认或纠正。比如：

- **认识自己**：「我最近在关注什么？」「过去遇到类似选择时，我考虑过什么？」
- **整理生活**：「把这段聊天里值得保留的信息整理一下。」
- **找回经验**：「我之前总结过哪些办法？」

个人 Wiki 是可读、可迁移的 Markdown 文件；代理是使用这些文件和规则的 AI 客户端。目前需要配合能读写本地文件的外部 AI 代理（如 OpenCode）使用，项目本身不包含独立的 AI 模型。回答依赖已有记录；没有依据时应留空或标注待确认。

## 快速开始

### Windows

1. 通过 GitHub 的 **Code → Download ZIP** 下载并解压，或用 Git 克隆仓库。
2. 双击 `install.cmd`。它会检查 Python、安装依赖并初始化目录；需要下载便携 Python 或 OpenCode 时会提示。
3. 双击 `打开 WhoAmI.cmd`，输入 **开始**，按提示完成首次建档。

### 手动安装（Windows / macOS / Linux）

需要 Python 3.9 或更新版本：

```bash
python -m pip install -r requirements.txt
python 99-meta/tools/setup.py
```

用 [OpenCode](https://opencode.ai/docs/) 或其他能读写本地文件的 AI 代理打开此文件夹，说「开始」。

### 先体验演示数据

```bash
python 99-meta/tools/demo.py
```

然后对 AI 说「导入演示数据」。示例人物是虚构的，演示画像写入 `60-wiki/self/DEMO-profile.md`。体验完运行 `python 99-meta/tools/demo.py --clean` 清理演示导入文件。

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

从 `INDEX.md` 查找记录；AI 的工作约定见 `AGENTS.md`。详见[架构说明](docs/ARCHITECTURE.md)。

项目级 skill 位于 `.agents/skills/`，包含建档与整理、对话导入、网页同步和图片读取流程。支持该目录的客户端（如 Codex 和 OpenCode）可在打开项目后使用这些 skill；如当前会话未识别，重新打开项目或启动新会话。

## 接入与隐私

支持导入 ChatGPT / Claude 官方导出和 OpenCode / Claude Code / Codex 本机会话；豆包可通过浏览器同步。其他渠道的状态和操作见[平台支持清单](99-meta/tools/chatexport/docs/PLATFORMS.md)。

项目不提供云端存储或遥测，但你选择的 AI 服务商会接收代理提交给模型的内容。请只导出自己的数据，并根据使用的客户端和模型服务评估隐私。

**公开仓库只适合存放代码和空模板。** 已被 Git 跟踪的模板即使后来被 `.gitignore` 匹配，修改后仍可能被提交；不要把填入个人资料的副本或其提交历史推送到公开仓库。详见[安全说明](.github/SECURITY.md)。

## 项目文档

- [贡献指南](.github/CONTRIBUTING.md) · [安全问题报告](.github/SECURITY.md)
- [路线图](docs/ROADMAP.md) · [更新记录](docs/CHANGELOG.md) · [对话导出工具](99-meta/tools/chatexport/README.md)
- [MIT 许可证](LICENSE) · 文档 CC BY 4.0
