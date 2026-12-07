<div align="center">

<img src="assets/logo.svg" alt="WhoAmI" width="88" />

# WhoAmI

**把你的聊天记录，变成一份可读的你自己。**

本地优先 · 只用你自己的账号 · AI 负责整理

[![License: MIT](https://img.shields.io/badge/License-MIT-2ea44f.svg)](LICENSE)
![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white)
![Platform](https://img.shields.io/badge/Platform-Windows%20beta-0078D6?logo=windows)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

[快速开始](#快速开始) · [支持平台](99-meta/tools/chatexport/docs/PLATFORMS.md) · [工作原理](docs/ARCHITECTURE.md) · [English](README.en.md)

</div>

---

## 你也有这个问题吗

你和 AI 聊了几百次：换工作、看病、买耳机、写周报、纠结要不要去另一个城市。
它们散在 ChatGPT、Claude、Gemini、豆包、Kimi，还有本机的 OpenCode / Claude Code / Codex 里。

**结果是：没有任何一个 AI 真正"认识"你。** 每次都要从头解释你是谁、你在意什么、你之前为什么那样选。
平台记得你的最近 20 条对话，却记不住你这个人。

WhoAmI 做的事情很简单：

> 把这些记录收进**一个你自己电脑上的文件夹**，由 AI 整理成健康、生活、决策、偏好、计划——
> 一份**可读、可确认、可纠错**的"你自己"。

它不是日记软件，也不是知识库工具。它是一套**给 AI 看的目录规范 + 规则 + 工具**，
让 AI 每次都能从同一个地方、按同一套规矩，帮你记录和回答。

---

## 它是什么 / 不是什么

| 是 | 不是 |
|---|---|
| 一个本地文件夹（Markdown + 少量 Python 工具） | 一个云服务（没有服务器、没有账号体系） |
| 一套让 AI 持续整理你的规则 | 一个自动写日记的机器人（它记录你说过的话） |
| 多平台聊天记录的归档 + 编译 | 一个爬虫工具（只导出你自己的数据） |
| 可以被你随时纠正的自我画像 | 一个"AI 定义你"的黑盒（每条都有出处和置信度） |

---

## 核心特性

- **本地优先**：数据只在你的文件夹里。AI 读到的是文件，不是上传到我们的服务器。
- **只用自己的账号**：官方导出、本机会话、你已登录的浏览器——不碰他人数据。
- **两层记录**：每条消息里有事实就当场落盘；话题切换时再写成可读的日记段。不漏、也不吵。
- **三档置信**：✅ 你确认过 / 🔍 有证据 / ❓ 推断待确认。推断不会冒充事实。
- **可纠错**：你随时说"这条不对"，纠正进「校准记录」，历史不改写。
- **多平台**：本机 CLI、官方导出、网页直连，三条路覆盖主流 AI 工具。
- **开箱即用的规则**：首次建档、导入分级、回答风格、隐私边界，全部写成了 AI 能执行的文档。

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

不想一上来就导自己的记录？先跑：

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

完整步骤、风险与「最近验证日期」：[`docs/PLATFORMS.md`](99-meta/tools/chatexport/docs/PLATFORMS.md)。
随时查看当前状态：

```bash
python 99-meta/tools/chatexport/chatexport.py platforms
```

---

## 它是怎么工作的

```
① 收集                    ② 归一               ③ 分流                ④ 编译                ⑤ 回答
┌──────────────┐      ┌──────────────┐      ┌──────────────┐      ┌──────────────┐      ┌──────────────┐
│ 本机会话      │      │ 统一消息模型   │      │ 个人信息      │      │ 自我画像      │      │ "我会怎么选？" │
│ 官方导出      │ ───► │ 去重 / 增量    │ ───► │ 可复用知识    │ ───► │ 决策模式      │ ───► │ "我是谁？"     │
│ 网页直连      │      │ 落进 inbox    │      │ 常识跳过      │      │ 攻略 / 问答   │      │ 带出处 + 置信   │
│ 手动投放      │      └──────────────┘      └──────────────┘      └──────────────┘      └──────────────┘
└──────────────┘
```

- **收集**：`00-inbox/chats/` 是统一的投放口，任何平台、任何格式先进来。
- **归一**：本机/官方导出走 `chatexport`，网页平台走 `web-sync`，其余由 AI 现场解析。
- **分流**：按「个人信息 / 可复用知识 / 常识」三级判断去向。
- **编译**：`60-wiki/self/` 里的画像、决策库、语气样本，是 AI 回答"我是谁"的依据。
- **回答**：先读档案、排除选项，再给判断；每条都标来源与置信度。

更细的设计（状态 vs 历史、两层记录、置信升级规则）见 [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)。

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
- **AI 模型会读到文件内容**。用哪家模型、怎么处理数据，由你在 OpenCode 里选择；敏感内容请自行评估。
- **网页同步只读你自己的账号**：不复制 cookie、不读密码、不碰他人数据；每次连接需要你在浏览器点一次「允许」。
- **不要把这个文件夹推到公开仓库**。`.gitignore` 已排除收集箱、归档、日记、身份 / 财务目录和登录态。
- 自动化抓取可能违反平台条款，账号有被风控的风险；默认低频、限速，遇到验证码立即停止。

详见 [`99-meta/rules/privacy.md`](99-meta/rules/privacy.md) 与 [`SECURITY.md`](SECURITY.md)。

---

## 常见问题

**没有 OpenCode 能用吗？**
可以，规则是写给任何能读写本地文件、能执行命令的 AI 代理的；OpenCode 是目前验证过的组合。

**要 API key 吗？**
要。整理、编译、回答都由模型完成，用你自己在 OpenCode 里配置的模型。

**会不会很耗 token？**
日常记录很轻。首次导入和历史整理最重，建议先导入最近 3 个月，再决定是否全量。

**能当 Obsidian 库用吗？**
可以，全是 Markdown。规则文件在 Obsidian 里只是普通笔记。

**macOS / Linux？**
工具是 Python，理论跨平台；一键安装脚本目前只针对 Windows，macOS/Linux 需要手动跑 `setup.py`。

**支持哪些语言？**
规则和文档以中文为先；README 有英文版，平台的 adapter 与语言无关。

---

## Roadmap

| 版本 | 内容 |
|---|---|
| **v0.1（当前）** | 本地档案结构、规则、chatexport、web-sync（豆包）、Windows 一键安装、示例数据 |
| v0.2 | ChatGPT/Claude/Gemini 深度适配、更多网页平台、导入进度与断点续传 |
| v0.3 | macOS / Linux 一键安装、图形界面、定时整理 |
| v1.0 | 稳定的适配器规范、社区适配器、迁移与升级工具 |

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
- 以及所有把"AI 记住我"当成真问题的人
