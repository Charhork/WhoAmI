---
name: chat-export
description: 用户要求导入自己的 OpenCode、Claude Code、Codex 本机会话或 ChatGPT、Claude 官方导出时使用。
---

# 对话获取工具箱

先读 `99-meta/rules/import-and-classify.md`；只处理用户自己的材料，尊重原始记录和隐私边界。详细步骤和平台状态见 `99-meta/tools/chatexport/README.md` 与 `99-meta/tools/chatexport/docs/PLATFORMS.md`。

## 本机会话

```bash
python 99-meta/tools/chatexport/chatexport.py scan
python 99-meta/tools/chatexport/chatexport.py ingest opencode --limit 20
python 99-meta/tools/chatexport/chatexport.py ingest claude-code --limit 20
python 99-meta/tools/chatexport/chatexport.py ingest codex --limit 20
```

先小批量检查结果；`--all` 处理全部，`--full` 强制全量。增量状态位于 `99-meta/tools/chatexport/state.json`，不得公开。

## 官方导出

```bash
python 99-meta/tools/chatexport/chatexport.py import chatgpt <文件或目录>
python 99-meta/tools/chatexport/chatexport.py import claude <文件或目录>
```

支持 ZIP、`conversations.json` 或解压目录。导入结果位于 `00-inbox/chats/official/`；按导入分类规则处理，不把真实内容提交到公开仓库。

## 网页同步

豆包通过 `web-sync` skill 和 `websync.py` 操作。先读 `99-meta/rules/sync-and-tools.md`，仅在用户授权后使用本人登录的浏览器；遇到验证码停止。

## 贡献与安全

新增适配器见 `99-meta/tools/chatexport/docs/ADAPTER-SPEC.md`。样本必须是合成数据；不要公开真实会话、会话状态、cookie 或密钥。公开前检查 `.github/SECURITY.md` 和 `99-meta/rules/privacy.md`。
