<div align="center">

<img src="../assets/logo.svg" alt="WhoAmI" width="88" />

# WhoAmI

**Make every AI know you.**

A personal wiki that gives your AI agent a lasting, readable memory.

[Quick start](#quick-start) · [Data structure](#data-structure) · [Platforms](../99-meta/tools/chatexport/docs/PLATFORMS.md) · [中文](../README.md)

</div>

## What is WhoAmI?

WhoAmI provides a personal wiki and working instructions for an AI agent. The agent can organize conversations, notes, and other material into a continuously maintained record of facts, preferences, decisions, goals, and experience, retaining sources, dates, and confidence where possible.

When you want to reflect or make a choice, the agent can consult the wiki and explain its sources; you can confirm or correct what it records. For example, ask what you have been focusing on, how you approached a similar decision, or what you learned about a topic before.

The wiki is made of readable, portable Markdown files. The agent is an external AI client using those files and instructions: WhoAmI does not include a standalone AI model. Answers depend on the available records; unsupported claims should be left blank or marked unconfirmed.

## Quick start

### Windows

1. Download and extract the repository, or clone it with Git.
2. Run `install.cmd` to check Python, install dependencies, and initialize the directory. The installer asks before downloading portable Python or OpenCode when needed.
3. Run `打开 WhoAmI.cmd` and say **开始** to start the first-run process.

### Manual (Windows / macOS / Linux)

Requires Python 3.9 or later:

```bash
python -m pip install -r requirements.txt
python 99-meta/tools/setup.py
```

Open the folder in [OpenCode](https://opencode.ai/docs/) or another AI agent that can read and write local files, and say **开始**.

### Try the demo

Run `python 99-meta/tools/demo.py`, then ask the agent to **导入演示数据**. The sample person is fictional and the resulting profile goes to `60-wiki/self/DEMO-profile.md`. Run `python 99-meta/tools/demo.py --clean` to remove the imported demo files.

## Data structure

| Location | Purpose |
|---|---|
| `00-inbox/` | Incoming material and conversations |
| `10-journal/` | Append-only daily records |
| `20-health/`, `30-life/` | Health and life records |
| `35-plans/`, `40-projects/` | Values, goals and active projects |
| `45-learning/`, `50-knowledge/`, `55-media/` | Learning, source materials and media |
| `60-wiki/` | Profile, decisions, guides and answers |
| `99-meta/` | Rules and tools |

Use `INDEX.md` to find records and `AGENTS.md` for agent instructions. See [architecture](ARCHITECTURE.md).

Reusable project skills live in `.agents/skills/`: onboarding and maintenance, chat import, web sync, and image reading. Clients that support this directory, including Codex and OpenCode, can discover them from the project. If the current session does not see them, reopen the project or start a new session.

## Sources and privacy

Import official ChatGPT and Claude exports or local OpenCode, Claude Code and Codex sessions; browser sync is available for Doubao. See the [platform guide](../99-meta/tools/chatexport/docs/PLATFORMS.md) for status and instructions.

The project has no hosted storage or telemetry. Your chosen AI provider can still receive content sent by your agent. Export only your own data and assess the privacy of the client and model service you use.

**Keep personal data and its Git history out of public repositories.** Changes to already tracked templates can still be committed even if a `.gitignore` rule matches them. See the [security policy](../.github/SECURITY.md).

## Project documents

[Contributing](../.github/CONTRIBUTING.md) · [Security](../.github/SECURITY.md) · [Roadmap](ROADMAP.md) · [Changelog](CHANGELOG.md) · [Chat export](../99-meta/tools/chatexport/README.md)

[MIT license](../LICENSE) · Documentation CC BY 4.0
