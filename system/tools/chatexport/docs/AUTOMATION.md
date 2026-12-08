# 官方导出的自动化边界（ChatGPT / Claude）

> 结论：**官方导出无法做到"零手动"**——它本质是"提交申请 → 邮件发链接 → 24h 内下载"。
> 想要全自动，只能走**网页私有 API 抓取**，代价是 ToS/账号风险 + 维护成本。

## 四种方案对比

| 方案 | 手动步骤 | 自动化程度 | 风险 | 建议 |
|---|---|---|---|---|
| A 手动 ZIP | 申请 → 等邮件 → 下载 → 运行 import | 0% | 无 | 当前基线 |
| B 手动 + 下载监听 | 申请 → 等邮件 → 下载 | 50%（下载后自动入库） | 无 | **已实现，推荐** |
| C 私有 API 扩展 | 打开页面/点一下 | 90% | ToS 灰色、账号风控、接口变更 | 愿意承担风险再做 |
| D 邮箱机器人 | 申请后全自动 | 95% | 邮箱凭据/隐私、链接 24h、易失败 | 不推荐 |

## B. 已实现：下载监听

```bash
python chatexport.py watch                 # 监听 ~/Downloads
python chatexport.py watch --dir D:\dl    # 自定义目录
python chatexport.py watch --once         # 只扫一次（适合计划任务）
```

- 识别 `chatgpt*.zip` / `claude*.zip` / 含 `conversations.json` 的包
- 自动判断平台（看 JSON 里有 `mapping` 还是 `chat_messages`）
- 自动导入 → 原文件保留在下载目录，副本存于 `data/00-inbox/chats/official/_processed/`
- 适合：你点完导出、收到邮件、下载完就结束，不用再跑命令

**还是少一步**：申请和下载。要再往前，只能 C/D。

## C. 私有 API 扩展（未实现，可按需做）

### ChatGPT
```
GET /backend-api/conversations?offset=0&limit=100&order=updated
GET /backend-api/conversation/{id}
```
- 列表给 `id/title/update_time`
- 详情给 `mapping` + `current_node`（和官方导出同构）
- 增量：按 `update_time` 只拉变化的会话
- 认证：登录 cookie；扩展在页面上下文 fetch

### Claude
```
GET /api/organizations                                  → org uuid
GET /api/organizations/{org}/chat_conversations         → 列表
GET /api/organizations/{org}/chat_conversations/{id}?tree=True&rendering_mode=messages&render_all_tools=true
```
- 增量：按 `updated_at`
- 认证：登录 cookie

### 实现形态

```
adapters/web/chatgpt/  content script + manifest
adapters/web/claude/
        ↓ POST /collect
本地 receiver（复用豆包那套）
        ↓
data/00-inbox/chats/web/<platform>/
```

### 风险（必须写清）

1. **ToS**：自动化抓取可能违反平台条款；账号可能被风控/停用。有停用史的平台优先用官方导出。
2. **接口变更**：私有 API 无承诺，改版即坏
3. **登录态**：不能用调试端口（cookie 不解密），必须普通模式扩展
4. **限速**：全量拉取要节流，否则触发风控

## D. 邮箱机器人（不推荐）

监听邮箱里的"下载数据导出"邮件，自动打开链接下载。
问题：邮箱凭据要交给脚本、链接 24h、邮件可能延迟/进垃圾箱、2FA；收益不抵风险。

## 建议路线

1. **现在**：B（watch）——手动只剩"申请 + 下载"
2. **如果想再省一步**：先给账号风险较低的平台做私有 API 扩展；有停用史的平台保持官方导出
3. **最稳**：保持官方导出，把它当"月度备份"，不追求日常实时

## 相关

- `docs/ACQUISITION-METHODS.md`：所有抓取方式
- `channels.json`：chatgpt/claude 的 `acquisition` 字段
- `chatexport.py watch`：已实现的下载监听
