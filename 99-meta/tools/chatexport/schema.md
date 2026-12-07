# 统一消息模型（Schema v1）

所有渠道最终都归一成这个结构，后面只写一套分流/检索逻辑。

## 会话对象

```json
{
  "channel": "doubao | opencode | claude-code | codex | chatgpt | claude | gemini | kimi | deepseek",
  "session_id": "平台内唯一 ID",
  "title": "会话标题",
  "created_at": "ISO8601 或 null",
  "updated_at": "ISO8601 或 null",
  "directory": "本地会话的工作目录（可选）",
  "messages": []
}
```

## 消息对象

```json
{
  "id": "平台消息 ID（可选）",
  "seq": 12,
  "role": "user | assistant",
  "text": "纯文本（保留换行，不含工具输出）",
  "ts": "ISO8601 / epoch 秒（统一后）",
  "meta": {"model": "..."}
}
```

## 归一化规则

1. **只保留 user / assistant 的文本**；工具调用、thinking、附件先丢弃（需要时在 meta 里记数量）
2. **过滤系统注入**：`<environment_context>`、IDE 上下文、hook 提示等
3. **时间统一**：毫秒 → 秒；字符串 → ISO8601
4. **去重**：同一会话以平台消息 ID 为准；无 ID 时用 `(role, ts, text前80字)` 哈希
5. **增量**：状态记录 `last_id` 或 `(mtime,size)` 签名，没变化就跳过

## 输出 Markdown 模板

```markdown
# {title}

- 渠道: {channel}
- 会话ID: {session_id}
- 目录: {directory}
- 消息数: {n}

---

### 用户 (2026-11-05 14:30)

{text}

### 助手 (2026-11-05 14:31)

{text}
```
