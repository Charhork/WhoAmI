# chatexport · 对话获取工具

将本机会话或官方导出整理为统一格式，写入 `00-inbox/chats/`；后续分类与建档由 AI 按仓库规则完成。网页同步使用独立的 `websync.py`。

以下命令从仓库根目录运行：

```bash
python 99-meta/tools/chatexport/chatexport.py scan
python 99-meta/tools/chatexport/chatexport.py platforms
python 99-meta/tools/chatexport/chatexport.py ingest codex --limit 20
python 99-meta/tools/chatexport/chatexport.py import chatgpt <导出文件或目录>
python 99-meta/tools/chatexport/chatexport.py import claude <导出文件或目录>
```

本机会话支持 `opencode`、`claude-code`、`codex`；默认处理最近 20 个，`--all` 处理全部，`--full` 强制全量。官方导出支持 ChatGPT 和 Claude；`watch` 可监听下载目录。

`ingest` 和 `import` 支持 `--dry-run`：只预览消息数量，不写入导出文件或状态。正式的本机会话导入逐会话报告结果；某个会话失败时保留其进度，继续处理其他会话并以非零状态码退出。导入状态保存时会保护并发修改，发生同一位置冲突时保留已有状态并提示重试。

`watch` 保留下载目录中的原件，并在收集箱保存副本。导入仅拆分对话，不自动分类；完成分类并确认后，可运行 `python 99-meta/tools/chatexport/chatexport.py archive chatgpt <原文件路径>`，把原件副本保存到自动创建的归档目录。它不会删除来源文件。

增量状态保存在 `state.json`，包含会话标题等信息，不应公开。只导出自己的数据；不要公开真实对话、登录态或密钥。相关边界见仓库的 `.github/SECURITY.md`。

新导出的 Markdown 会记录渠道、会话 ID，以及可获取的消息 ID 或原始位置；旧文件不做迁移。导入以文本为主，并不保证保留所有附件或对话分支，务必保留原始导出。详情见[对话与来源格式](schema.md)。

## 文档

- [平台支持与操作步骤](docs/PLATFORMS.md)
- [消息模型](schema.md) · [适配器规范](docs/ADAPTER-SPEC.md)
- [渠道清单](channels.md) · [渠道目录](docs/CHANNEL-CATALOG.md)
- [获取方式](docs/ACQUISITION-METHODS.md) · [自动化边界](docs/AUTOMATION.md)

`channels.json` 是渠道目录，登记不代表已实现。工具入口、适配器、合成样本和增量状态都位于此目录下。
