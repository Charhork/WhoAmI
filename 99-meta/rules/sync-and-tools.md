# 同步与工具

> 触发：用户说"同步豆包 / 拿一下某某平台 / 导入我的聊天记录 / 整理一下系统"。

## 工具一览

| 工具 | 用途 | 命令 |
|---|---|---|
| 安装向导 | 检查环境、列出可接入来源 | `python 99-meta/tools/setup.py` |
| 本机导入 | OpenCode / Claude Code / Codex | `python 99-meta/tools/chatexport/chatexport.py scan` / `ingest <channel>` |
| 官方导出导入 | ChatGPT / Claude 的 zip | `... chatexport.py import chatgpt <zip>` |
| 网页同步 | 豆包等网页平台 | `python 99-meta/tools/chatexport/websync.py doubao` |
| 结构自检 | 断链 / 孤儿 / 命名 / 编码 | `python 99-meta/tools/tidy.py --dry-run` |
| 去重 | 内容重叠的页面 | `python 99-meta/tools/dedupe.py` |

## 网页同步：先讲清代价

macOS 浏览器路径已适配，但网页同步尚未在 Mac 实机验证；如连接失败，建议使用官方导出或手动投放。

- 它**接管你正在用的浏览器**（Chrome / Edge），用你已有的登录态；不新建配置、不复制 cookie。
- 前提：浏览器 144+，在 `chrome://inspect/#remote-debugging`（Edge 是 `edge://…`）勾上
  「Allow remote debugging for this browser instance」。**一次即可，重启浏览器后仍然有效。**
- **每次运行**，浏览器会弹一次「允许远程调试」，要用户点一下。这是浏览器的安全确认，不要替用户点、不要用脚本替他勾开关。
- 未登录时在打开的标签页里登录一次；之后不会再要求重复登录（除非站点自己的会话过期）。
- 结束时只关自己开的窗口，不动用户其他标签。

### 运行前必须先告诉用户

> 「我现在连接 <浏览器>，会弹『允许远程调试』请点允许；如果页面显示未登录，就在那个窗口登录，我会自动继续。」

先说明，再运行。工具运行期间你看不到中间过程。

### 退出码

| 码 | 含义 | 你要做的 |
|---|---|---|
| 0 | 成功 | 入库（见 `import-and-classify.md`） |
| 2 | 未登录 / 等登录超时 | 停下来告诉用户，等他说好了再跑 |
| 3 | 抓取失败 | 把 `[FAIL]` 那行转达；多半是平台改版 |
| 4 | 触发风控 | 停下，不要立刻重试 |
| 5 | 没开开关 / 没点允许 / 连接断开 | 停下来，把提示原样转达 |
| 6 | 要选浏览器或资料 | 列选项问用户；拿到答案后加 `--browser X --profile "Y"` 重跑（会记住） |

### 平台状态

| 平台 | 方式 | 状态 |
|---|---|---|
| 豆包 | `websync.py doubao` | ✅ 已实测 |
| ChatGPT / Claude / Gemini | 官方导出 → `import` | ✅ 导入器已支持 ChatGPT/Claude；Gemini 半自动 |
| DeepSeek / Kimi / 元宝 / 通义 | 照 `adapters/web/doubao.py` 加适配器 | 🧩 待接 |
| Firefox | `--mode firefox`（WebDriver BiDi） | ⚙️ 机制可用；需要带调试参数启动，且没有常驻开关 |

## 定时整理（可选）

项目不自带计划任务。想每天/每周自动整理，用系统自带的计划任务（Windows 任务计划程序 / cron）跑：

```bash
python 99-meta/tools/setup.py --check
python 99-meta/tools/tidy.py --fix
python 99-meta/tools/chatexport/chatexport.py ingest opencode
```

网页同步不适合无人值守（每次需要点「允许」）；需要无人值守就在独立浏览器配置里登录一次，再定时跑。
