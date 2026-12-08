# Adapter 规范（v1）

> 目标：任何人加一个新平台，只写一个 adapter 文件 + 一份 fixtures，不改 core。

## 1. 能力声明

每个 adapter 在 `channels.json` 登记：

```json
{
  "id": "kimi",
  "name": "Kimi",
  "category": "web-private",
  "acquisition": ["web-private-api", "browser-extension"],
  "auth": "token",
  "incremental": "session",
  "stability": "medium",
  "status": "planned",
  "notes": "私有 API；无官方批量导出"
}
```

## 2. Python 接口

```python
class Adapter:
    id: str
    name: str

    def discover(self) -> list[SessionRef]:
        """列出可导出的会话（不拉消息）。"""

    def fetch(self, ref: SessionRef, cursor: Cursor | None) -> Page:
        """从 cursor 之后拉一页消息；返回 messages + next_cursor + has_more。"""

    def normalize(self, raw) -> Message:
        """把平台原始消息转成统一 Message。"""
```

### 数据结构

```python
@dataclass
class SessionRef:
    id: str
    title: str
    created_at: str | None
    updated_at: str | None
    meta: dict

@dataclass
class Message:
    id: str | None
    role: str          # user | assistant
    text: str
    ts: str | None     # ISO8601
    meta: dict

@dataclass
class Cursor:
    kind: str          # message-id | offset | page-token | timestamp
    value: Any

@dataclass
class Page:
    messages: list[Message]
    next_cursor: Cursor | None
    has_more: bool
```

## 3. 增量规范

| cursor 类型 | 适用 | 规则 |
|---|---|---|
| `message-id` | API 返回稳定 ID | 找到旧 ID → 只取之后；找不到 → 全量 |
| `offset` | JSONL/追加文件 | 从字节偏移读；文件变短 → 全量 |
| `page-token` | 分页 API | 保存 token；失效 → 从头发一页做探测 |
| `timestamp` | 只有时间 | 取 `> last_ts`；同秒重复风险 |

状态由 core 统一存：

```json
{
  "kimi": {
    "conv_123": {
      "last_id": "msg_xxx",
      "last_ts": "2026-11-05T10:00:00Z",
      "msgs": 42,
      "file": "conv_123-title.md",
      "last_verified": "2026-11-05"
    }
  }
}
```

## 4. 输出规范

- 全量：`<id>-<title>.md`
- 增量：`<id>-<title>-增量-YYYYMMDD-HHMM.md`
- 只保留 `user`/`assistant` 文本；工具调用/thinking 丢弃
- 过滤系统注入（`<environment_context>` 等）
- 保留来源时间及格式；能够无歧义转换时可同时输出 ISO8601，缺失则留空
- Markdown 消息标记中保留平台消息 ID 或原始位置，以及可识别但未提取的非文本数量；不得虚构 ID
- 标题清理文件系统非法字符

## 5. 测试要求

每个 adapter 至少 5 个用例：

1. **首次全量**：2 条消息 → 输出 2 条
2. **增量**：cursor 之后 1 条 → 只输出 1 条
3. **无变化**：cursor 已最新 → 0 输出、不产生空文件
4. **源文件重写/缩短**：回退全量
5. **Unicode/emoji/代码块**：不丢字符、不破坏 Markdown

fixtures 必须是**合成数据**，不得包含真实对话。

## 6. 平台适配检查

- [ ] 认证方式（cookie / bearer / API key / 本地）
- [ ] 分页参数（anchor / cursor / page / offset）
- [ ] 时间字段（秒/毫秒/ISO）
- [ ] 消息 ID 是否稳定
- [ ] 图片/附件/工具调用如何处理（默认丢弃，meta 计数）
- [ ] 限速与重试（建议 200-500ms/请求）
- [ ] 平台改版检测（`last_verified` + 端点探测）
- [ ] ToS/合规提示

## 7. 目录模板

```
adapters/web/kimi/
├── adapter.py
├── README.md          # 端点、认证、分页、限制
├── fixtures/
│   ├── page1.json
│   └── page2.json
└── test_adapter.py
```

## 8. 状态升级

- `catalogued`：只登记，不可用
- `planned`：已确认端点，未实现
- `implemented`：可用，有测试
- `broken`：平台改版，待修
- `deprecated`：官方已提供导出，建议改用

每次平台改版，更新 `last_verified`，不要假装还可用。
