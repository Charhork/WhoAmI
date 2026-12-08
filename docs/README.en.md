<div align="center">

<img src="../assets/logo.svg" alt="WhoAmI" width="88" />

# WhoAmI

**Make every AI know you.**

A personal wiki that gives your AI agent a lasting, readable memory.

[Quick start](#quick-start) · [Data structure](#data-structure) · [Platforms](../system/tools/chatexport/docs/PLATFORMS.md) · [中文](../README.md)

</div>

## What is WhoAmI?

WhoAmI provides a personal wiki and working instructions for an AI agent. The agent can organize conversations, notes, and other material into a continuously maintained record of facts, preferences, decisions, goals, and experience, retaining sources, dates, and confidence where possible.

When you want to reflect or make a choice, the agent can consult the wiki and explain its sources; you can confirm or correct what it records. For example, ask what you have been focusing on, how you approached a similar decision, or what you learned about a topic before.

The wiki is made of readable, portable Markdown files. Use it with AI software that can access a local folder, such as Codex, OpenCode, or Claude Code, or install the optional Pi terminal assistant. WhoAmI does not include a model. Answers depend on the available records; unsupported claims should be left blank or marked unconfirmed.

## Quick start

### Windows

1. Download and extract the repository, or clone it with Git. Keep personal data in a separate private copy.
2. Open your AI software, select the WhoAmI folder, and grant the required file access. Node.js and Pi are optional.
3. To install the Node tools, install Node.js 22.19 or later and run `install.cmd`.

For example, select the folder in Codex or OpenCode. Then ask the AI:

> Please read AGENTS.md and system/rules/first-run.md, then help me create my initial profile.

### macOS

Open the folder in your AI software and use the prompt above. To install the optional Node tools, install Node.js 22.19 or later and run `sh install.sh`. Browser sync on macOS has not yet been verified on a real Mac; official exports or manual files are alternatives.

### Manual (Windows / macOS / Linux)

Optional Node tools require Node.js 22.19 or later:

```bash
npm ci
node bin/whoami.js setup
```

Browser sync and a few legacy maintenance tools still require Python and their own dependencies.

Open the folder in AI software that can access it, such as Codex, [OpenCode](https://opencode.ai/docs/), or Claude Code, and use the prompt above. Setup, model configuration, and file permissions depend on the software. An ordinary web chat without folder access cannot directly maintain the local archive this way.

### Try the demo

Run `node bin/whoami.js demo`, then ask your AI software to use demo mode. Fictional examples are kept in `data/00-inbox/demo/` and must not be mixed with real data. Existing files with different content are preserved. Demo mode instructs the AI to write only `data/60-wiki/self/DEMO-profile.md`. `node bin/whoami.js demo --clean` removes only unchanged known examples, leaving the profile and other files.

### Migrating from an older version

Before updating, copy the entire project folder, including hidden and ignored files, local configuration and Git metadata, to a new location outside the project and verify the copy. Some archive templates are tracked by Git, so `.gitignore` alone does not protect personal edits. Follow the [existing archive update instructions](../system/rules/update-existing.md); do not restart onboarding or upload personal data when updating.

If legacy numbered directories or `99-meta/` are in the project root, run `node bin/whoami.js migrate` to preview copying them into `data/` and `system/`; add `--apply` only after reviewing the result. Originals remain in place; conflicting files are never overwritten. Browser sessions are not copied, so web sync may require signing in again. Links in old records are not rewritten.

## Data structure

| Location | Purpose |
|---|---|
| `data/00-inbox/` | Incoming material and conversations |
| `data/10-journal/` | Append-only daily records |
| `data/20-health/`, `data/30-life/` | Health and life records |
| `data/35-plans/`, `data/40-projects/` | Values, goals and active projects |
| `data/45-learning/`, `data/50-knowledge/`, `data/55-media/` | Learning, source materials and media |
| `data/60-wiki/` | Profile, decisions, guides and answers |
| `system/` | Rules and tools |

Use `INDEX.md` to find records and `AGENTS.md` for agent instructions. See [architecture](ARCHITECTURE.md).

Search locally with `python system/tools/search.py <keywords>`. It scans Markdown and TXT and returns file paths and line numbers. `--source`, `--date`, `--since`, `--until`, and `--json` are available; dates match text in the path, current heading, or line and are not necessarily event dates. Health, identity, and fictional demo paths are excluded by default; use `--include-sensitive` or `--include-demo` only when appropriate. Other paths may also contain sensitive information. ZIPs, PDFs, and images must first be parsed.

`python system/tools/retrieve.py <keywords> --question "your question"` searches in stages: current records, then broader notes and chats, then archived text. Explicit requests for original wording or timelines start deeper. The AI must inspect sources and escalate when evidence is insufficient, even if there are matches. `--alternate` adds another keyword expression. `directory_index.py --json` lists current files on demand without changing the hand-maintained index.

Semantic search is optional. No embedding model is installed, downloaded or started by default. Users can opt into a local Sentence Transformers model, installing dependencies and downloading it themselves, or configure a remote OpenAI-compatible endpoint and model. For remote services, explicit `--semantic --allow-remote` sends the question and new or changed text passages in the selected scope to that service. See [embedding configuration](../system/tools/EMBEDDING.md).

The optional Pi terminal assistant and Node tools are documented in the [Chinese quick start](../README.md#快速开始). Semantic indexing excludes health, identity and demo paths. Remote indexing and querying require explicit consent.

Reusable project skills live in `.agents/skills/`: onboarding and maintenance, chat import, web sync, and image reading. Clients that support this directory, including Codex and OpenCode, can discover them from the project. If the current session does not see them, reopen the project or start a new session.

## Sources and privacy

Import official ChatGPT and Claude exports or local OpenCode, Claude Code and Codex sessions; browser sync is available for Doubao. See the [platform guide](../system/tools/chatexport/docs/PLATFORMS.md) for status and instructions.

The project itself has no hosted storage or telemetry. If your AI software uses a remote model, file content sent to the model may be received by its provider. Export only your own data and assess the privacy of your software, model, and permissions.

**Keep personal data and its Git history out of public repositories.** Changes to already tracked templates can still be committed even if a `.gitignore` rule matches them. See the [security policy](../.github/SECURITY.md).

For local backups, run `python system/tools/backup.py create <new-backup.zip>` with a destination outside the project, then use `verify <backup.zip>` or `restore <backup.zip> <new-directory>`. The backup contains personal data, the index, rules, project skills, some local configuration and import state. It excludes the chat model configuration and API key, tool code, virtual environments and browser login data. Reconfigure the chat model and key after restoring. The restore directory must not already exist.

## Project documents

[Contributing](../.github/CONTRIBUTING.md) · [Security](../.github/SECURITY.md) · [Roadmap](ROADMAP.md) · [Changelog](CHANGELOG.md) · [Chat export](../system/tools/chatexport/README.md)

[MIT license](../LICENSE) · Documentation CC BY 4.0
