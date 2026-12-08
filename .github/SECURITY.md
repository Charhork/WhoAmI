# 安全与隐私

## 报告问题

如果你发现安全或隐私问题（例如：导出时带出了别人的数据、登录态被写进仓库、注入风险），
请**不要**开公开 issue。用 GitHub 的 **Security → Report a vulnerability**（私有安全公告）联系维护者。
我们会在确认后修复并在 CHANGELOG 里说明，不会公开你的个人信息。

## 支持范围

当前只维护 `main` 分支的最新版本。v0.1 为 beta，接口可能变化。

## 我们永远不会做的事

- 不会向你索要 cookie、token、密码、身份证、真实聊天记录。
- 项目本身不提供云端存储或遥测；如果你使用远程 AI 模型，提交给模型的内容可能发送给模型服务商。
- 不会替你在浏览器里点「允许远程调试」，也不会替你打开调试开关。

## 数据边界

| 数据 | 位置 | 是否入库 |
|---|---|---|
| 原始对话 | `data/00-inbox/chats/`、`data/90-archive/` | 否（.gitignore） |
| 日记、身份、财务的常用目录 | `data/10-journal/notes/`、`data/10-journal/reviews/`、`data/30-life/identity/`、`data/30-life/finance/` | 默认忽略新文件 |
| 健康与其他个人档案 | `data/20-health/`、`data/35-plans/`、`data/60-wiki/self/` 等 | 部分空模板已被 Git 跟踪；填入的内容可能被提交 |
| 浏览器登录态 | `system/tools/.browser/` | 否 |
| 增量基线（含会话标题） | `system/tools/**/state.json` | 否 |
| 模型密钥（明文） | `system/chat-secret.json`、`system/embedding-secret.json` | 默认忽略 |
| 本机模型授权 | `system/.cli-auth.json` | 默认忽略 |
| 模型配置和向量缓存 | `system/chat-model.json`、`system/embedding.json`、`system/cache/` | 默认忽略 |
| 代码、规则、空模板 | 其余已跟踪文件 | 是 |

`.gitignore` 不会停止跟踪已有文件，也不能保证覆盖所有个人资料。公开仓库应只存代码和空模板；个人档案放在独立的私有副本中，提交和分享前检查文件以及 Git 历史。

直接分享文件夹时，忽略规则不会移除文件。请先检查分享副本中的密钥、登录态及旧版 `99-meta/`，详见下方清理清单。

**把文件夹发给别人或推到公开仓库之前**：按 `system/rules/privacy.md` 的清理清单检查一遍。

## 已知风险

1. **模型服务商**：AI 会读到文件内容。用哪家模型、数据如何保留，取决于你的选择。
2. **网页自动化**：可能违反平台条款，账号可能被风控；默认低频、限速、遇验证码停止。
3. **本地文件**：没有加密。共享电脑或备份到网盘时请自行加密。
4. **第三方导出物**：你导入的 zip 可能包含他人信息（群聊、转发内容）；导入前请自行判断。

## 依赖

- 浏览器控制：DrissionPage（MIT）
- WebSocket：websocket-client（Apache-2.0）
- 其他：见 `requirements.txt`

新增依赖需在 PR 中说明来源与许可证。
