# Changelog

本项目遵循 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，版本号用语义化版本。

## 未发布

### 新增与迁移

- 根目录档案迁至 `data/`，系统工具与规则放在 `system/`；`INDEX.md` 和 `AGENTS.md` 仍在根目录。
- 新增 Node 检索、导入、备份、结构检查和可选 Pi 终端助手；部分旧工具仍依赖 Python。
- 旧版迁移工具只复制档案及指定配置、状态、日志和报告，保留旧文件；不会重写历史路径，也不会修改系统计划任务或自定义脚本。迁移后须核对路径和采集进度，避免两套档案或重复导入。
- 增加已有档案更新和版本迁移说明：AI 在当前项目中同步公开版本，按规则归并个人资料，能可靠处理的变化无需逐项确认。
- Pi 助手增加受限的项目更新工具：无冲突时备份并快进，遇到文件冲突或需执行档案迁移时停止；新对话补充本地画像查询指引。
- Pi 助手使用 `npm start` 启动；首次启动自动安装依赖并引导配置模型，已配置的用户可直接进入对话。
- 增加 Windows 和 macOS 的双击启动入口，Linux 可通过 shell 启动。
- 终端对话支持 `/model` 和斜杠命令提示；远程模型按会话确认发送范围，不再逐项展示原始工具结果。
- 全新档案可从普通对话进入新手引导，选择直接聊天、本机会话或 ChatGPT / Claude 官方导出。
- 终端增加 `/name` 和 `/embedding`，可修改显示名称、设置 embedding 接口并在确认后增量更新索引。
- 远程聊天授权可按接口与模型保存，通过 `/permissions` 管理；embedding 和个人资料写入仍按原规则确认。

### 调整

- 精简中英文首页，将路线图和更新记录归入 `docs/`，贡献与安全指南归入 `.github/`。
- 安装入口使用根目录的 `install.cmd` 和 `install.sh`；Node 工具与可选 Pi 扩展分别安装。
- 更新对话导出说明及隐私边界，说明 Git 忽略规则无法保护已跟踪文件。
- 将可复用 skill 放入项目级 `.agents/skills/`；OpenCode 专用快捷命令改为本机配置，常用流程可通过项目 skill 使用。
- 统一 Codex、OpenCode 等 AI 软件的首次使用说明，明确模型、文件访问权限和隐私边界。

## [0.1.0] - 2026-12-07

### 新增

- 本地档案结构：收集箱、流水、健康、生活、规划、项目、学习、媒体、编译层、归档、系统元。
- 分层规则：`AGENTS.md` 核心 + `99-meta/rules/` 五份（首次建档 / 导入分级 / 回答风格 / 同步工具 / 隐私）。
- 工具：
  - `chatexport`：本机会话（OpenCode / Claude Code / Codex）+ 官方导出（ChatGPT / Claude）
  - `web-sync`：网页平台同步（豆包；Chrome / Edge attach，Firefox BiDi 机制）
  - `tidy` / `dedupe`：结构自检与去重
  - `setup`：环境检查与初始化
  - `demo`：示例数据
- Windows 一键安装（`install.cmd` / `99-meta/tools/install.ps1`），支持便携 Python 与 OpenCode 检测。
- 平台支持清单（`platforms.json`）与导出步骤（`docs/PLATFORMS.md`）。
- 示例数据（虚构人物）与演示模式规则。
- 5 个命令：`/start`、`/daily`、`/import`、`/sync`、`/tidy`。
- 3 个 skill：`chat-export`、`web-sync`、`image-reading`。
