---
name: whoami-workflows
description: 用户要求首次建档、更新已有档案、总结日常、整理收集箱或检查 WhoAmI 档案结构时使用。
---

# WhoAmI 常用工作流

按用户请求选择对应步骤；所有操作遵循仓库根目录 `AGENTS.md` 中的隐私、确认和写入规则。

## 首次建档

读取 `system/rules/first-run.md`，先盘点来源，再列候选事实供用户确认；不要凭空填写身份信息。演示数据只用于演示画像。

## 更新已有档案

读取 `system/rules/update-existing.md`、`docs/CHANGELOG.md` 和适用的 `docs/migrations/` 说明；先备份并检查本地状态，再在原项目目录同步代码、规则及结构，按版本差异主动完成可确定的格式转换、归并和校验。不要逐项要求确认；无法安全判断的项目保留原件并集中报告。保留原有资料和导入状态，不重做首次建档，不上传个人内容。

## 总结日常

按 `AGENTS.md` 的两层记录整理当前话题：事实分流到相应台账；话题结束时按需追加当天日记，有待办再更新 `INDEX.md`。已有日记只能追加。

## 导入材料

读取 `system/rules/import-and-classify.md`，处理收集箱里的材料。对话导入可使用 `chat-export` skill；网页同步可使用 `web-sync` skill。

## 结构检查

运行 `node bin/whoami.js check` 检查 Wiki 链接、未引用候选和编码；默认排除敏感与演示资料。检查结果是候选，需回查确认；历史材料不得改写，个人状态的删除需要先询问。旧版 `tidy.py` 的其他检查尚未全部迁移。
