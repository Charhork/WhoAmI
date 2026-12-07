# Changelog

本项目遵循 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，版本号用语义化版本。

## 未发布

### 调整

- 精简中英文首页，将路线图和更新记录归入 `docs/`，贡献与安全指南归入 `.github/`。
- 安装脚本实现移入 `99-meta/tools/`，保留根目录的 `install.cmd` 入口；移除重复的初始化包装脚本。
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
