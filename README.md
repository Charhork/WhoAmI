# WhoAmI · 本地个人记忆库

把你散在 **ChatGPT / Claude / Gemini / 豆包 / 本地 AI 工具**里的聊天记录，收进一个**本地文件夹**，由 AI 整理成一份「可读的你自己」——健康、生活、决策、偏好、计划，随时能问、能纠错。

- **本地优先**：数据在你自己电脑的一个文件夹里，不经过任何服务器。
- **只用你自己的账号**：导出的是你自己的记录，不碰他人数据。
- **你负责记录，AI 负责整理**：你只管聊天、扔文件、写两句；整理、分流、编译、检索是 AI 的活。

> 这不是又一个笔记软件。它是一套**给 AI 看的目录规范 + 规则 + 工具**，让 AI 每次都能从同一个地方、按同一套规矩帮你整理。

---

## 开始

### 最省事：Windows 双击安装

1. 双击 **`install.cmd`**：自动检查 / 安装 Python 和依赖，初始化文件夹，并检测 OpenCode（没有会问你要不要下载官方 CLI）。
2. 双击 **`打开 WhoAmI.cmd`**。
3. 输入：**开始**。

### 手动三步

#### 1. 准备

| 需要 | 说明 |
|---|---|
| **Python 3.9+** | 运行工具（tidy / 导入器 / 网页同步） |
| **Chrome 或 Edge** | 网页平台同步用（可选） |
| **OpenCode** | AI 终端，你的"管理员"。装好后在**这个文件夹**里打开 |

安装依赖（在文件夹根目录）：

```bash
pip install -r requirements.txt
```

### 2. 运行安装向导
```bash
python 99-meta/tools/setup.py
```

Windows 也可以直接双击 `setup.cmd`。向导会：检查环境 → 列出可接入的来源 → 告诉你怎么把聊天记录放进来。

### 3. 让 AI 开始建档

用 OpenCode 打开这个文件夹，输入：

> 开始

AI 会读 `99-meta/rules/first-run.md`，带你完成第一次建档（提取事实 → 逐条确认 → 生成自我画像 → 你校准）。之后再正常聊天，它就会按规则持续记录。

### 先试试演示数据（可选，建议第一次用）

不想一上来就导自己的记录？先跑：

```bash
python 99-meta/tools/demo.py
```

然后把 `00-inbox/chats/` 里的 `demo-*` 文件交给 AI：

> 导入演示数据

它只会生成一份虚构的演示画像（`60-wiki/self/DEMO-profile.md`），不会写进你的真实档案。看完运行 `python 99-meta/tools/demo.py --clean` 清掉。

---

## 能接入哪些记录

| 来源 | 怎么接 | 状态 |
|---|---|---|
| **OpenCode / Claude Code / Codex**（本机） | 自动扫描本机会话 | ✅ 已支持 |
| **ChatGPT / Claude**（官方导出） | 设置里申请导出 → 下载 zip → 放进 `00-inbox/chats/` | ✅ 已支持 |
| **Gemini**（Google Takeout） | 导出后放进 `00-inbox/chats/`（格式非标，交给 AI 解析） | ⚠️ 半自动 |
| **豆包**（网页） | 浏览器开关 + 登录一次，工具直接接管你的浏览器 | ✅ 已实测（Windows/Chrome、Edge） |
| **DeepSeek / Kimi / 元宝 / 通义…** | 照 `99-meta/tools/chatexport/adapters/web/doubao.py` 加适配器 | 🧩 可扩展 |
| **任何导出物** | 把 md / json / txt / zip 丢进 `00-inbox/chats/` | ✅ 宽松导入 |

**Firefox**：机制支持（WebDriver BiDi），但火狐没有常驻开关，必须带调试参数启动一次；不推荐作为首选。

> 完整导出步骤、各平台的风险与「最近验证日期」见 `99-meta/tools/chatexport/docs/PLATFORMS.md`。
> 随时可以运行 `python 99-meta/tools/chatexport/chatexport.py platforms` 查看当前支持状态。

---

## 目录长什么样

```
00-inbox/      收集箱：原始材料先扔这里（AI 负责分类）
10-journal/    流水账：每天的记录、阶段回顾
20-health/     健康：症状、指标、用药、就诊
30-life/       生活：人、证件、设备、财务、工作、旅行、居住、宠物
35-plans/      规划：目标、想做的事、价值观
40-projects/   进行中的事
45-learning/   学习笔记
50-knowledge/  原始资料（只读）
55-media/      书 / 影视 / 游戏 + 一句话短评
60-wiki/       编译层：自我画像、决策模式、问答、攻略
90-archive/    归档（只进不出）
99-meta/       规则、工具、模板、日志
```

每个目录的职责写在 AGENTS.md 和目录里的 README。

---

## 隐私

- **数据只在本地**。这个文件夹就是你的数据，AI 模型会读到其中的内容——用你自己的 API key / 模型服务，具体看该服务商的隐私条款。
- **不要把这个文件夹推到公开仓库**。`.gitignore` 已经排除了 `00-inbox/`、`90-archive/`、登录态目录和日志。
- 网页同步只操作**你自己已登录的浏览器**，不复制 cookie、不上传内容；每次连接需要你在浏览器里点一次「允许」。
- 本项目只用于导出**自己账号**的数据。自动化抓取可能违反平台条款，风险自负。

---

## 常见问题

**没有 OpenCode？**
WhoAmI 的规则是写给 AI 代理看的。任何能读写本地文件、能执行命令的代理都能用；OpenCode 是目前验证过的组合。

**要不要 API key？**
要。整理、编译、回答都由模型完成，用你自己在 OpenCode 里配置的模型。

**会不会很耗 token？**
日常记录很轻（每条消息落盘）。首次导入和历史整理最重，建议分批：先导入最近 3 个月，再决定是否全量。

**可以直接把这个文件夹当 Obsidian 库打开吗？**
可以，都是 Markdown。规则文件（AGENTS.md、99-meta/rules）在 Obsidian 里只是普通笔记。

**Windows / macOS？**
工具是 Python，跨平台；安装向导和网页同步在 Windows 上实测最多，macOS 需要你自己跑一遍 `setup.py` 确认。
