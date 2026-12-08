# 平台支持清单与导出步骤

> 只有这里标 **可用** 的才承诺能跑通；其余按「半自动 / 待接」处理，不假装支持。
> 每次平台改版后更新 `last_verified`；坏了就把状态改成 broken，而不是继续写「支持」。

## 一、本机（无需登录，最稳）

| 平台 | 命令 | 状态 |
|---|---|---|
| OpenCode | `chatexport.py ingest opencode --limit 20` | ✅ 可用 |
| Claude Code | `chatexport.py ingest claude-code --limit 20` | ✅ 可用 |
| Codex CLI | `chatexport.py ingest codex --limit 20` | ✅ 可用 |

先跑 `--limit 20` 看结果，确认没问题再 `--all`。

## 二、官方导出（最稳，手动一步）

### ChatGPT

1. 登录 chatgpt.com → Settings → Data controls → **Export data**
2. 邮件里的下载链接（24 小时有效；出包最长 7 天）
3. 下载 `conversations.json` 或 zip
4. `python system/tools/chatexport/chatexport.py import chatgpt <文件或目录>`

### Claude

1. 登录 claude.ai → Settings → Privacy → **Export data**
2. 邮件里的 zip（手机端不能发起）
3. `python system/tools/chatexport/chatexport.py import claude <zip>`

### Gemini

Google Takeout → 我的活动记录里的 Gemini 记录。**格式不是标准对话 JSON**，目前是半自动：
把导出文件放进 `data/00-inbox/chats/`，对 AI 说「导入」，由它现场解析。

## 三、网页直连（用你已登录的浏览器）

macOS 已增加常见浏览器路径识别，但网页同步尚未在 Mac 实机验证；如不可用，请使用官方导出或手动投放文件。支持状态不代表各操作系统都已实测。

### 豆包

1. 一次性：浏览器地址栏打开 `chrome://inspect/#remote-debugging`（Edge 是 `edge://inspect/#remote-debugging`），
   勾上「Allow remote debugging for this browser instance」。重启浏览器后仍然有效。
2. 运行 `python system/tools/chatexport/websync.py doubao`
3. 浏览器会弹一次「允许远程调试」→ 点允许；如果豆包显示未登录，在那个窗口登录一次。
4. 之后每次同步都只需要点一次「允许」。

**安全边界**：只读你自己的数据；不复制 cookie；不替用户点「允许」；不替用户开开关。

### 其他网页平台

DeepSeek / Kimi / 元宝 / 通义是**待接**。加适配器的方法：照 `adapters/web/doubao.py` 写页面脚本，
先 `--mode isolated --login` 调通未登录状态，再用 attach 调已登录，并在 `platforms.json` 里标 `last_verified`。

## 四、任意导出物

任何 md / json / txt / zip 都可以直接放进 `data/00-inbox/chats/`，对 AI 说「导入」。
这条路不保证格式，但 AI 会读样本现场写解析。

## 五、风险与合规

- 只导出**自己账号**的数据；不碰他人内容。
- 网页自动化可能违反平台条款，账号有被风控的风险；默认低频、限速，遇到验证码立即停止。
- 有停用史的平台（如 ChatGPT 账号曾被停用），优先用官方导出，不要冒险。
