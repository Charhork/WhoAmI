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

The wiki is made of readable, portable Markdown files. Use it with AI software that can access a local folder, such as Codex, OpenCode, or Claude Code, and configure a model in that software. WhoAmI does not include an AI client or model. Answers depend on the available records; unsupported claims should be left blank or marked unconfirmed.

## Quick start

### Windows

1. Download and extract the repository, or clone it with Git. Keep personal data in a separate private copy.
2. Run `install.cmd` to check Python, upgrade pip for the selected Python, install dependencies, and initialize the directory. It may offer to download portable Python or optionally install OpenCode. It uses the network for dependencies and may add portable tools to your user PATH.
3. Open your AI software, select the WhoAmI folder, and grant the required file access.

For example, select the folder in Codex. OpenCode users can run `打开 WhoAmI.cmd`; this shortcut starts OpenCode only, not Codex. Then ask the AI:

> Please read AGENTS.md and 99-meta/rules/first-run.md, then help me create my initial profile.

### macOS

Install Python 3.9 or later, open Terminal in the project folder, and run `sh install.sh`. It downloads dependencies into the project's `.venv` and initializes directories. Later, use `.venv/bin/python` to run tools, or activate the environment with `source .venv/bin/activate`. Open the folder in your AI software and use the prompt above. Browser sync on macOS has not yet been verified on a real Mac; official exports or manual files are alternatives.

### Manual (Windows / macOS / Linux)

Requires Python 3.9 or later:

```bash
python -m pip install -r requirements.txt
python 99-meta/tools/setup.py
```

On macOS or Linux, use `python3` if `python` is unavailable. `sh install.sh` also sets up a local virtual environment.

Open the folder in AI software that can access it, such as Codex, [OpenCode](https://opencode.ai/docs/), or Claude Code, and use the prompt above. Setup, model configuration, and file permissions depend on the software. An ordinary web chat without folder access cannot directly maintain the local archive this way.

### Try the demo

Run `python 99-meta/tools/demo.py`, then ask your AI software to use demo mode. Fictional examples are kept in `00-inbox/demo/` and must not be mixed with real data. Existing files with different content are preserved. Demo mode instructs the AI to write only `60-wiki/self/DEMO-profile.md`. `python 99-meta/tools/demo.py --clean` removes only unchanged known examples, leaving the profile and other files.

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

Search locally with `python 99-meta/tools/search.py <keywords>`. It scans Markdown and TXT and returns file paths and line numbers. `--source`, `--date`, `--since`, `--until`, and `--json` are available; dates match text in the path, current heading, or line and are not necessarily event dates. Health, identity, and fictional demo paths are excluded by default; use `--include-sensitive` or `--include-demo` only when appropriate. Other paths may also contain sensitive information. ZIPs, PDFs, and images must first be parsed.

`python 99-meta/tools/retrieve.py <keywords> --question "your question"` searches in stages: current records, then broader notes and chats, then archived text. Explicit requests for original wording or timelines start deeper. The AI must inspect sources and escalate when evidence is insufficient, even if there are matches. `--alternate` adds another keyword expression. `directory_index.py --json` lists current files on demand without changing the hand-maintained index.

Semantic search is optional. No embedding model is installed, downloaded or started by default. Users can opt into a local Sentence Transformers model, installing dependencies and downloading it themselves, or configure a remote OpenAI-compatible endpoint and model. For remote services, explicit `--semantic --allow-remote` sends the question and new or changed text passages in the selected scope to that service. See [embedding configuration](../99-meta/tools/EMBEDDING.md).

An optional local settings page is available with Node.js 18+: run `node app/server.js` and open the localhost address printed in the terminal. It has no npm dependencies, does not start by default, and does not store API keys; see [app instructions](../app/README.md).

Reusable project skills live in `.agents/skills/`: onboarding and maintenance, chat import, web sync, and image reading. Clients that support this directory, including Codex and OpenCode, can discover them from the project. If the current session does not see them, reopen the project or start a new session.

## Sources and privacy

Import official ChatGPT and Claude exports or local OpenCode, Claude Code and Codex sessions; browser sync is available for Doubao. See the [platform guide](../99-meta/tools/chatexport/docs/PLATFORMS.md) for status and instructions.

The project itself has no hosted storage or telemetry. If your AI software uses a remote model, file content sent to the model may be received by its provider. Export only your own data and assess the privacy of your software, model, and permissions.

**Keep personal data and its Git history out of public repositories.** Changes to already tracked templates can still be committed even if a `.gitignore` rule matches them. See the [security policy](../.github/SECURITY.md).

For local backups, run `python 99-meta/tools/backup.py create <new-backup.zip>` with a destination outside the project, then use `verify <backup.zip>` or `restore <backup.zip> <new-directory>`. The backup contains personal data, the index, rules, project skills and import state; it excludes tool code and browser login data. The restore directory must not already exist.

## Project documents

[Contributing](../.github/CONTRIBUTING.md) · [Security](../.github/SECURITY.md) · [Roadmap](ROADMAP.md) · [Changelog](CHANGELOG.md) · [Chat export](../99-meta/tools/chatexport/README.md)

[MIT license](../LICENSE) · Documentation CC BY 4.0
