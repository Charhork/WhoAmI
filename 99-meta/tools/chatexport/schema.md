# 对话与来源格式

本机和官方导出适配器在内存中使用 `SessionRef`、`Message` 与 `Page`；豆包网页同步使用自己的读取流程，再输出同样的会话头和消息来源标记。当前没有独立的通用 JSON 数据库。

## 会话

输出 Markdown 的头部包含渠道、会话 ID、消息数及 `whoami-markdown-v1` 格式标记。导入文件与原始导出是不同的东西：保留原件才能恢复未解析的内容。一个会话可能有多个全量或增量文件，不要覆盖已有文件。

## 消息

每条消息保留原有 `### 用户` / `### 助手` 标题和文本，标题下的 HTML 注释记录来源：

```markdown
### 用户 (2026-01-01T08:00:00Z)

<!-- whoami-message: {"v":1,"source_message_id":"msg-1","locator":{"kind":"array_index","value":0},"source_timestamp":"2026-01-01T08:00:00Z","omitted_nontext_parts":0} -->

示例文本
```

- `source_message_id`：平台消息 ID；没有则为 `null`，不生成假 ID。
- `locator`：原始文件内位置。当前可能是 JSONL 字节偏移、导出数组下标、ChatGPT 映射节点、OpenCode 消息 ID 或豆包平台索引；位置的有效范围取决于原文件是否改变。
- `source_timestamp`：原始时间值，可能是字符串、数字或 `null`；消息标题时间可为展示格式。聊天时间不一定是事件发生时间。
- `omitted_nontext_parts`：该适配器识别到的未提取非文本条目数，可能含重复引用；`null` 表示未知，零也不保证所有附件类型均已识别。

旧 Markdown 没有这些标记仍可读取和检索；不修改旧文件，也不臆造来源。新格式只输出用户和助手的可读文本；未提取的内容需回查原件。ChatGPT 官方导出当前只沿当前节点向上读取对话分支；Claude 和 ChatGPT 的非文本部分只做有限提示，并非完整附件导出。豆包消息角色与内容依赖平台适配，可能随平台改版变化。

导入和归档不自动等于事实确认。个人事实的记录字段见 `99-meta/templates/fact.md`，用户确认状态由 AI 遵守规则维护。
