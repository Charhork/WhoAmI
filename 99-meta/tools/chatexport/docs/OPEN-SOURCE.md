# 开源方案（Open Source Plan）

> 结论先说：**这个 WhoAmI 仓库不能直接开源**——里面有健康、财务、证件、日记、真实对话导出。
> 要开源的是 **chatexport 工具箱**，不是你的个人库。

## 1. 两个仓库，物理隔离

```
whoami-private/          ← 现在这个仓库，永远私有
├── 00-inbox/            ← 真实对话/文件
├── 10-journal/
├── 20-health/
├── 30-life/identity|finance/
├── 50-knowledge/
├── 90-archive/          ← 真实导出原件
└── 99-meta/tools/chatexport/   ← 工具源码（可镜像到公开仓库）

chatexport/              ← 新建公开仓库（只放工具）
├── core/
├── adapters/
├── docs/
├── fixtures/
├── scripts/
├── channels.json
├── LICENSE
└── README.md
```

**不要**在私有仓库上直接 `git remote add public` 再 push——历史里已经有个人数据。
**正确做法**：新建空仓库，只复制工具代码/文档，重新初始化 git（干净历史）。

## 2. 什么能开源 / 什么不能

| 能开源 | 不能开源 |
|---|---|
| schema、state、writer、CLI | 真实导出的对话（00-inbox / 90-archive） |
| 渠道目录、抓取方法文档 | 健康/财务/证件/日记（10/20/30） |
| adapter 框架与模板 | `state.json`（含会话 ID、路径） |
| 合成 fixtures（假对话） | cookie/token/API key |
| 平台端点与解析逻辑（附免责声明） | 个人姓名、公司、住址、截图 |

## 3. 开源前清理清单

- [ ] 移除所有硬编码路径（作者本机路径、用户名；`~/.claude` 这类默认路径可保留但要可配置）
- [ ] 移除真实会话 ID、标题、消息内容
- [ ] 移除 `channels.json` 里的个人备注（如果有）
- [ ] 移除日志、`__pycache__`、`.env`、`*.db`
- [ ] 用 `gitleaks`/`trufflehog` 扫一遍密钥
- [ ] 检查 git 历史：**不要带旧历史**；需要保留就用 `git filter-repo` 清空敏感文件后再公开
- [ ] README 里写清"只处理自己的数据、遵守平台 ToS"
- [ ] 加 `SECURITY.md`（漏洞/隐私问题联系方式）
- [ ] 加 `CONTRIBUTING.md`（adapter 规范、fixtures 要求）

## 4. 许可证建议

- **代码**：MIT（简单、兼容 vendored MIT）
- **文档**：CC BY 4.0
- **第三方**：
  - `claude-code-log`（MIT）→ 保留版权声明
  - `ai-chat-exporter`（MIT）→ 若移植 adapter，保留 LICENSE 与出处
  - 豆包/其他平台 adapter → 注明"非官方、仅个人备份、可能违反 ToS"
- 仓库根放 `LICENSE`，`vendor/<project>/LICENSE` 保留原许可证

## 5. 公开仓库的架构

```
chatexport/
├── core/
│   ├── schema.py        # 统一消息模型
│   ├── state.py         # 增量状态（per-channel）
│   ├── writer.py        # md 输出
│   ├── registry.py      # 读取 channels.json
│   └── cli.py           # scan / ingest / import
├── adapters/
│   ├── base.py          # Adapter Protocol
│   ├── local/
│   │   ├── opencode.py
│   │   ├── claude_code.py
│   │   └── codex.py
│   ├── official/
│   │   ├── chatgpt.py
│   │   ├── claude.py
│   │   └── gemini.py
│   └── web/
│       └── doubao/      # 扩展 + receiver
├── docs/
│   ├── CHANNEL-CATALOG.md
│   ├── ACQUISITION-METHODS.md
│   ├── ADAPTER-SPEC.md
│   └── OPEN-SOURCE.md
├── fixtures/            # 合成样本（无真实数据）
├── scripts/gen_catalog.py
├── channels.json
└── README.md
```

## 6. 贡献模型

1. 新 adapter 先在 `channels.json` 登记（status=catalogued）
2. 按 `ADAPTER-SPEC.md` 实现 `discover/fetch/normalize`
3. 提供**合成** fixtures（至少 2 条消息 + 1 个分页边界）
4. 测试：幂等、增量、截断、Unicode、限速
5. 标注 `last_verified`（平台改版后必须更新）
6. CI：lint + fixture 测试；禁止提交密钥/真实数据

## 7. 安全与合规

- 默认**不联网**（除目标平台请求）；无遥测
- 只监听 `127.0.0.1`；导出目录可配置
- 文档明确：仅用于导出**自己账号**的数据；遵守平台条款；风险自负
- 不提供绕过付费墙/权限的功能
- 不在 issue 模板里索要 cookie/token

## 8. 最小可行开源（MVP）

先公开三样，风险最低、价值最高：

1. **渠道目录 + 抓取方法文档**（不含代码）
2. **统一 schema + 本地会话导入器**（OpenCode/Claude Code/Codex）
3. **adapter 模板 + 合成 fixtures**

豆包/Kimi 这类网页 adapter 可以后放，且单独标注"非官方、易失效"。
