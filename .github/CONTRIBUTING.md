# 贡献指南

感谢你愿意参与。这个项目的核心只有两件事：**让 AI 更懂用户**，以及**不碰用户的数据**。

## 开发环境

```bash
git clone https://github.com/Charhork/WhoAmI.git
cd WhoAmI
pip install -r requirements.txt
python 99-meta/tools/setup.py --check
```

AI 代理可使用 [OpenCode](https://opencode.ai/docs/) 或 Codex；项目规则在 `AGENTS.md`，可复用 skill 在 `.agents/skills/`。

## 新增一个平台适配器

### 路径 A：本机 / 官方导出（Python）

1. 在 `99-meta/tools/chatexport/adapters/` 下新增模块，实现 `discover / fetch / normalize`（见 [适配器规范](../99-meta/tools/chatexport/docs/ADAPTER-SPEC.md)）。
2. 在 `chatexport.py` 的 `ADAPTERS` 或 `import` 子命令里注册。
3. 在 `platforms.json` 里登记：`method`、`status`、`last_verified`。
4. 加合成 fixtures，至少覆盖 5 个用例。

### 路径 B：网页平台（页面脚本）

1. 照 `99-meta/tools/chatexport/adapters/web/doubao.py` 新建 `<platform>.py`：
   入口 URL、登录判断（`LOGIN_JS`）、风控识别（`RISK_JS`）、会话清单（`list`）、翻页（`page`）。
2. 先用独立浏览器调通未登录状态：`python .../websync.py <platform> --mode isolated`
3. 再用 attach 调已登录：`--browser chrome --profile Default`
4. 更新 `99-meta/tools/chatexport/platforms.json` 与 [平台支持清单](../99-meta/tools/chatexport/docs/PLATFORMS.md)。

### 红线

- fixture 必须是**合成数据**；禁止提交真实对话、真实用户名、cookie、token、内网地址。
- 网页适配器必须限速（默认 0.3s/请求），遇到验证码停止，不做反检测绕过。
- 不新增"自动替用户点授权/开调试开关"的行为。

## 代码风格

- Python 3.9+，标准库优先；新增依赖要在 `requirements.txt` 说明理由。
- 路径一律相对仓库根目录，不写死用户名与盘符；跨平台用 `os.path` / `shutil.which`。
- 用户可见的报错要能指导下一步（"重新运行 install.cmd"），不要只抛堆栈。
- 写文件要可重入；能做原子写就做（临时文件 + 替换）。

## 提交与 PR

- 一个 PR 做一件事；标题用中文或英文均可，正文写清：改了什么、为什么、怎么验证。
- 涉及抓取逻辑的 PR，请附一段"如何在合成数据上验证"的说明。
- 不要提交 `runtime/`、`state.json`、`.browser/`、`00-inbox/` 的真实内容。

## 文档

- 用户向：`README.md` / `docs/README.en.md`。
- 规则向：`AGENTS.md` / `99-meta/rules/`。
- 开发向：`docs/ARCHITECTURE.md` / `99-meta/tools/chatexport/docs/`。

改行为时同步改文档；改平台支持状态时同步改 `platforms.json`。

## 行为准则

- 对事不对人；不要求贡献者公开自己的聊天记录。
- 不讨论如何绕过平台限制、破解他人账号。
- 隐私问题按 `.github/SECURITY.md` 私下报告。
