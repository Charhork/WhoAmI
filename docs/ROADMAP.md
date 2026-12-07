# Roadmap

> 只写已经在计划里的；不承诺日期。

## v0.1（当前，beta）

- 本地档案结构与分层规则（AGENTS.md + 5 份规则）
- `chatexport`：本机会话（OpenCode / Claude Code / Codex）、官方导出（ChatGPT / Claude）
- `web-sync`：豆包（Chrome / Edge attach；Firefox 机制可用）
- `tidy` / `dedupe` / `setup` / `demo`
- Windows 一键安装（系统 Python / 便携 Python 两条路径）
- 示例数据与演示模式

## v0.2

- ChatGPT / Claude / Gemini 的深度适配与更稳的导入
- 更多网页平台适配器（DeepSeek、Kimi、元宝、通义）
- 导入进度、断点续传、`state.json` 原子写
- 更强的去重与事实抽取（减少首次导入的 token）

## v0.3

- macOS / Linux 终端安装入口；macOS 网页同步待实机验证
- 图形界面（本地 Web UI 或桌面壳）
- 定时整理（每日 / 每周），失败可见
- 备份与恢复流程（本地 bundle + 可选异地）

## v1.0

- 稳定的适配器规范与社区适配器仓库
- 迁移与升级工具（结构变更不丢数据）
- 文档站与中英文完整对齐

## 不做

- 云同步服务、账号体系、任何形式的数据上传
- 绕过平台限制、抓取他人数据
- 替用户做医疗诊断或重大决定
