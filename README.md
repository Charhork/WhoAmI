<div align="center">

<img src="assets/logo.svg" alt="WhoAmI" width="88" />

# WhoAmI

**让每一个 AI 都认识你。**

一份属于你的个人档案：本地、可读、可同步，不绑定任何一个模型。

[![License: MIT](https://img.shields.io/badge/License-MIT-2ea44f.svg)](LICENSE)
![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white)
![Platform](https://img.shields.io/badge/Platform-Windows%20beta-0078D6?logo=windows)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

[快速开始](#快速开始) · [数据模型](#数据模型核心) · [支持平台](99-meta/tools/chatexport/docs/PLATFORMS.md) · [架构](docs/ARCHITECTURE.md) · [English](README.en.md)

</div>

---

## AI 缺失的那一层记忆

你用过很多 AI：ChatGPT、Claude、Gemini、豆包、Kimi，还有本机的 OpenCode、Claude Code、Codex。
每一个都很聪明。但每一个都**从零认识你**——模型无状态、平台有围墙、上下文有窗口。

真正缺的不是更强的模型，而是**一层属于你的、模型无关的上下文**：
你是谁、你在意什么、你做过哪些取舍、你身体怎么样、你下一步想去哪。

WhoAmI 就是这一层。它把关于你的事实写成**一个人能读、任何 AI 也能读**的本地档案，
并且规定了一个人应该被怎样描述——**结构，才是这个项目的产品**。

> 聊天记录只是入口之一。
> 换一个 AI、换一台电脑、换十年，这份档案都还在。

---

## 它不是聊天导出工具

| 聊天导出工具 | WhoAmI |
|---|---|
| 目标：把说过的话带走 | 目标：把「你是谁」留下来 |
| 产物：一堆原始文本 | 产物：有结构、有出处、可纠错的档案 |
| 绑定某个平台、某种格式 | 平台无关：Markdown + 明确 schema |
| 一次性迁移 | 持续维护的一份副本 |

导出只是**冷启动**的一种方式。你完全可以手动写、每天聊、扔文件——档案的结构不变。

---

## 数据模型（核心）

这套目录不是文件夹分类，而是**关于一个人的数据模型**。每一层回答一类问题：

| 层 | 目录 | 回答什么问题 | 写入规则 |
|---|---|---|---|
| 时间线 | `10-journal/` | 我这些天在做什么、发生了什么 | 只追加，永不改写 |
| 身份与关系 | `30-life/people/`、`identity/` | 我是谁、我和谁有关系 | 状态更新 + 变更记录 |
| 健康 | `20-health/` | 我的身体现在是什么状态 | 事实直写，推断标待确认 |
| 生活与资产 | `30-life/` | 我住在哪、有什么、钱怎么管 | 状态更新 + 变更记录 |
| 目标与价值观 | `35-plans/` | 我想去哪、我看重什么 | 用户表达直接记 |
| 决策 | `60-wiki/self/decisions.md` | 我为什么这样选、放弃过什么 | 场景/选项/取舍/结果 |
| 语言 | `60-wiki/self/voice.md` | 我平时怎么说话 | 原话样本 + 模式 |
| 自我 | `60-wiki/self/current.md` | 一句话说清我是谁 | 月度刷新 + 校准 |
| 知识与攻略 | `60-wiki/` | 我积累了什么可复用的东西 | 编译、链接、归档 |

每一条事实都带三样东西：**来源、日期、置信度**。

- ✅ 你确认过
- 🔍 有证据（≥2 个场景/来源）
- ❓ 推断，待确认
- ⬜ 空白，待采访

**这是它和「又一个笔记库」的区别**：AI 不能凭空写你。证据不足时，它只能留空。

---

## 任何 AI 都能用

- **协议简单**：纯 Markdown + 一层目录约定。任何能读本地文件的 AI 客户端都能读：OpenCode、Claude Code、Codex、支持项目上下文的桌面端……
- **换模型不改档案**：今天用 A 模型，明天用 B 模型，档案不动。
- **自己同步一份**：iCloud / Dropbox / Git / Syncthing，随便；也可以只放在本机。
- **不依赖本项目**：就算哪天这个仓库消失了，你的档案仍然是可读的纯文本。

---

## 特性

- **模型无关的个人上下文**：不是把历史喂给某个平台，而是让所有平台读同一份真相。
- **两层记录**：每条消息里有事实就当场落盘；话题结束时再写成可读的日记段。不漏、也不吵。
- **可纠错**：你说「这条不对」，纠正进「校准记录」，历史不改写。
- **多来源摄入**：聊天记录、官方导出、网页同步、手动投放——都只是原料。
- **隐私优先**：本地文件夹，无服务器、无账号体系、无遥测。
- **开箱规则**：首次建档、导入分级、回答风格、隐私边界，全部写成 AI 能执行的文档。

---

## 快速开始

### Windows：双击安装（推荐）

1. 下载本仓库（`Code → Download ZIP`，或 `git clone`）。
2. 双击 **`install.cmd`**：自动检查 / 安装 Python 和依赖，初始化文件夹，并检测 OpenCode。
3. 双击 **`打开 WhoAmI.cmd`**，输入：**开始**。

> 没有 Python 也能用：安装脚本会自动下载便携版 Python 3.11，全部放在本目录 `runtime\` 下。

### 手动（Windows / macOS / Linux）

```bash
pip install -r requirements.txt
python 99-meta/tools/setup.py
```

然后用 [OpenCode](https://opencode.ai/docs/) 打开这个文件夹，输入 **开始**。

### 先试试演示数据（可选）

```bash
python 99-meta/tools/demo.py
```

把 `00-inbox/chats/` 里的 `demo-*` 交给 AI：

> 导入演示数据

它只会生成一份虚构的演示画像（`60-wiki/self/DEMO-profile.md`），不会写进你的真实档案。
看完运行 `python 99-meta/tools/demo.py --clean` 清掉。

---

## 支持哪些平台

| 来源 | 怎么接 | 状态 |
|---|---|---|
| OpenCode / Claude Code / Codex | 自动扫描本机会话 | ✅ 可用 |
| ChatGPT | 官方导出（zip）→ 导入器 | ✅ 可用 |
| Claude | 官方导出（zip）→ 导入器 | ✅ 可用 |
| 豆包 | 接管你已登录的 Chrome / Edge | ✅ 可用 |
| Gemini | Google Takeout → 交给 AI 解析 | ⚠️ 半自动 |
| DeepSeek / Kimi / 元宝 / 通义 | 照现有适配器扩展 | 🧩 待接 |
| 任意 md / json / txt / zip | 丢进 `00-inbox/chats/` | ✅ 可用 |

完整步骤与「最近验证日期」：[`docs/PLATFORMS.md`](99-meta/tools/chatexport/docs/PLATFORMS.md)。

```bash
python 99-meta/tools/chatexport/chatexport.py platforms
```

---

## 它是怎么工作的

```
① 摄入                  ② 归一                ③ 分层                ④ 编译                ⑤ 使用
local sessions    →    unified schema    →    health / life    →    self portrait    →    any AI reads
official exports       dedupe / delta         plans / decisions      voice / playbooks      with sources
web sync               into inbox             journal / wiki         DEMO → real            and confidence
manual drop
```

- **摄入**：`00-inbox/chats/` 是统一的入口，任何平台、任何格式先进来。
- **归一**：本机/官方导出走 `chatexport`，网页平台走 `web-sync`，其余由 AI 现场解析。
- **分层**：按上面的数据模型落到对应台账。
- **编译**：`60-wiki/self/` 的画像、决策库、语气样本，是 AI 回答「我是谁」的依据。
- **使用**：先读档案、排除选项，再给判断；每条都标来源与置信度。

设计细节（状态 vs 历史、两层记录、置信升级、适配器规范）：
[`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)。

---

## 目录结构

```
.
├── 00-inbox/      收集箱：原始材料先扔这里（AI 负责分类）
├── 10-journal/    流水账：每天的记录、阶段回顾
├── 20-health/     健康：症状、指标、用药、就诊
├── 30-life/       生活：人、证件、设备、财务、工作、旅行、居住、宠物
├── 35-plans/      规划：价值观、目标、想做的事
├── 40-projects/   进行中的事
├── 45-learning/   学习笔记
├── 50-knowledge/  原始资料（只读）
├── 55-media/      书 / 影视 / 游戏 + 短评
├── 60-wiki/       编译层：自我画像、决策库、攻略、问答
├── 90-archive/    归档（只进不出）
├── 99-meta/       规则、工具、模板、日志
├── .opencode/     命令与技能（给 AI 代理）
└── samples/       虚构的示例数据，用来先体验
```

---

## 隐私与安全

- **数据只在本机**。这个文件夹就是你的数据，不上传、不遥测。
- **AI 模型会读到文件内容**。用哪家模型、怎么处理数据，由你在客户端里选择；敏感内容请自行评估。
- **网页同步只读你自己的账号**：不复制 cookie、不读密码、不碰他人数据；每次连接需要你在浏览器点一次「允许」。
- **不要把这个文件夹推到公开仓库**。`.gitignore` 已排除收集箱、归档、日记、身份 / 财务目录和登录态。
- 自动化抓取可能违反平台条款，账号有被风控的风险；默认低频、限速，遇到验证码立即停止。

详见 [`99-meta/rules/privacy.md`](99-meta/rules/privacy.md) 与 [`SECURITY.md`](SECURITY.md)。

---

## 常见问题

**没有 OpenCode 能用吗？**
可以，规则是写给任何能读写本地文件、能执行命令的 AI 代理的；OpenCode 是目前验证过的组合。

**和「AI 记忆」类产品有什么区别？**
它们把记忆交给某个平台；WhoAmI 把记忆交给你自己——一个文件夹，任何客户端都能读。

**要 API key 吗？**
要。整理、编译、回答都由模型完成，用你自己配置的模型。

**会不会很耗 token？**
日常记录很轻。首次导入和历史整理最重，建议先导入最近 3 个月，再决定是否全量。

**能当 Obsidian 库用吗？**
可以，全是 Markdown。规则文件在 Obsidian 里只是普通笔记。

**macOS / Linux？**
工具是 Python，理论跨平台；一键安装脚本目前只针对 Windows，macOS/Linux 需要手动跑 `setup.py`。

---

## Roadmap

| 版本 | 内容 |
|---|---|
| **v0.1（当前）** | 数据模型与规则、chatexport、web-sync（豆包）、Windows 一键安装、示例数据 |
| v0.2 | ChatGPT/Claude/Gemini 深度适配、更多网页平台、断点续传 |
| v0.3 | macOS / Linux 一键安装、图形界面、定时整理 |
| v1.0 | 稳定的数据模型与适配器规范、社区适配器、迁移与升级 |

见 [`ROADMAP.md`](ROADMAP.md)。

---

## 参与贡献

欢迎提交适配器、修正文档、报告 bug。先读 [`CONTRIBUTING.md`](CONTRIBUTING.md)。
**不要**在 issue / PR 里贴真实对话、cookie、token 或任何个人信息。

## License

[MIT](LICENSE) · 文档 CC BY 4.0

## 致谢

- [OpenCode](https://opencode.ai/)：本项目验证过的 AI 终端
- [DrissionPage](https://www.drissionpage.cn/)：网页同步的浏览器控制
- 以及所有把「AI 记住我」当成真问题的人
