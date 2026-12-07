---
name: whoami-workflows
description: 用户要求首次建档、总结日常、整理收集箱或检查 WhoAmI 档案结构时使用。
---

# WhoAmI 常用工作流

按用户请求选择对应步骤；所有操作遵循仓库根目录 `AGENTS.md` 中的隐私、确认和写入规则。

## 首次建档

读取 `99-meta/rules/first-run.md`，先盘点来源，再列候选事实供用户确认；不要凭空填写身份信息。演示数据只用于演示画像。

## 总结日常

按 `AGENTS.md` 的两层记录整理当前话题：事实分流到相应台账；话题结束时按需追加当天日记，有待办再更新 `INDEX.md`。已有日记只能追加。

## 导入材料

读取 `99-meta/rules/import-and-classify.md`，处理收集箱里的材料。对话导入可使用 `chat-export` skill；网页同步可使用 `web-sync` skill。

## 结构检查

运行 `python 99-meta/tools/tidy.py --dry-run` 检查并查看报告；如用户要求修复，再根据报告和写入规则决定是否运行 `--fix`。历史材料不得改写，个人状态的删除需要先询问。
