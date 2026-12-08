# 隐私与安全

远程 embedding 配置不代表允许上传；只有用户当次明确同意后，才对 Node 语义索引或查询使用 `--allow-remote`。建立索引会发送新增或变更的段落，查询会发送问题。向量缓存也应视为个人数据。

## 数据边界

- 默认把个人档案保存在本机；未经用户明确要求，不推送远端或主动上传文件。
- AI 软件会读取其需要的文件内容；使用远程模型时，发送给模型的内容可能由服务商接收。用哪家模型、如何处理数据，由用户自己选择。
- `data/20-health/`、`data/30-life/identity/`、`data/30-life/finance/` 属于敏感目录：只在用户主动查询时引用，不在对外文本里复述。

## 网页同步的安全边界

- 只操作**用户本人已登录的浏览器**，只导出**用户自己账号**的数据。
- 不复制 cookie、不读取密码、不上传页面内容；登录态目录 `system/tools/.browser/` 已在 `.gitignore` 里。
- 每次连接需要用户在浏览器里点「允许」——这是浏览器防止其他程序悄悄操作登录态的机制，**不要替用户点，也不要用脚本替用户打开/勾选开关**。
- 自动化抓取可能违反平台条款，账号有被风控的风险。默认低频、限速；遇到验证码立即停止。

## 把文件夹交给别人 / 发到网上之前

1. 检查 `.gitignore` 和 Git 已跟踪文件：忽略规则不会保护已经跟踪的模板；健康、画像、规划等文件填入个人资料后可能被提交。只公开代码和空模板。
   Git 用户可自行启用 `git config core.hooksPath .githooks`，提交时检查个人目录和 `INDEX.md`；该检查可被绕过，无法保护历史提交或替代人工检查。启用前请确认不会覆盖已有 hooks 配置。
2. 在要分享的副本中，移除 `system/chat-secret.json` 和 `system/embedding-secret.json`（可能包含明文 API 密钥）、`system/.cli-auth.json`（本机授权）、`system/tools/.browser/`（登录态）、`system/pi-sessions/`（对话）、`system/local-import-state.json` 和所有 `state.json`（可能含会话 ID 与标题）。检查 `system/chat-model.json`、`system/embedding.json`、`system/config.json` 和 `system/cache/`，按内容移除不应分享的配置与缓存。
3. 如保留了旧版 `99-meta/`，也要检查并清理其中的密钥、配置、浏览器登录态、状态、日志、报告和缓存；`.gitignore` 不会从直接分享的文件夹中移除这些文件。
4. 清理 `system/logs/` 与 `system/reports/`，并搜索真实姓名、公司、住址、手机号、证件号和 API 密钥。检查 Git 历史以及其他可能包含个人资料的文件。

## 不要做的事

- 不要抓取别人的对话、不要绕过付费墙或权限。
- 不要在 issue / 截图 / 日志里贴出 cookie、token、真实对话。
- 不要把个人数据仓库直接 fork 成公开仓库——历史里也会有数据。
