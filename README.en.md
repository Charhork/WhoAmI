<div align="center">

<img src="assets/logo.svg" alt="WhoAmI" width="88" />

# WhoAmI

**Turn your chat history into a readable copy of yourself.**

Local-first · Your accounts only · AI does the organizing

[![License: MIT](https://img.shields.io/badge/License-MIT-2ea44f.svg)](LICENSE)
![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white)
![Platform](https://img.shields.io/badge/Platform-Windows%20beta-0078D6?logo=windows)

[Quick start](#quick-start) · [Platforms](99-meta/tools/chatexport/docs/PLATFORMS.md) · [Architecture](docs/ARCHITECTURE.md) · [中文](README.md)

</div>

---

## The problem

You've had hundreds of conversations with AI: a job change, a diagnosis, buying headphones, a weekly report,
whether to move to another city. They're scattered across ChatGPT, Claude, Gemini, Doubao, Kimi,
and local agents like OpenCode, Claude Code and Codex.

**No single AI actually knows you.** Every new chat starts from zero.
Platforms remember your last 20 messages, not who you are.

WhoAmI takes a different approach:

> Collect those records into **one folder on your own computer**, and let an AI organize them into
> health, life, decisions, preferences and plans — **a readable, verifiable, correctable copy of you.**

It is not a diary app or a note-taking tool. It is a **directory schema + rules + small tools for AI agents**,
so the AI can always record and answer from the same place, following the same rules.

---

## What it is / is not

| It is | It is not |
|---|---|
| A local folder (Markdown + a few Python tools) | A cloud service (no server, no account) |
| A set of rules that make an AI keep organizing you | A bot that invents a diary (it records what you actually said) |
| An archive + compiler for your chat history | A scraper (it only exports your own data) |
| A self-portrait you can correct at any time | A black box that defines you (every claim has a source and a confidence level) |

---

## Features

- **Local-first**: your data lives in your folder; the model reads files, not our servers.
- **Your accounts only**: official exports, local sessions, or your own logged-in browser.
- **Two-layer recording**: facts land immediately; the readable journal segment is written when a topic ends.
- **Three confidence levels**: ✅ confirmed / 🔍 evidence / ❓ inferred, unconfirmed. Inferences never masquerade as facts.
- **Correctable**: say "that's wrong" and the correction is appended; history is never rewritten.
- **Multi-platform**: local CLIs, official exports and direct web sync.
- **Batteries-included rules**: first-run interview, import classification, answer style, privacy boundaries.

---

## Quick start

### Windows: double-click

1. Download the repo (`Code → Download ZIP`, or `git clone`).
2. Double-click **`install.cmd`** — it checks/installs Python and dependencies, initializes the folder and detects OpenCode.
3. Double-click **`打开 WhoAmI.cmd`** (Open WhoAmI), then type **开始** (start).

No Python? The installer downloads a portable Python 3.11 into `runtime\` — nothing global.

### Manual (Windows / macOS / Linux)

```bash
pip install -r requirements.txt
python 99-meta/tools/setup.py
```

Open the folder with [OpenCode](https://opencode.ai/docs/) and type **开始**.

### Try the demo first

```bash
python 99-meta/tools/demo.py
```

Hand the `demo-*` files to the AI and say **导入演示数据** (import demo data). It writes only
`60-wiki/self/DEMO-profile.md`; your real records stay untouched. Clean up with
`python 99-meta/tools/demo.py --clean`.

---

## Supported platforms

| Source | How | Status |
|---|---|---|
| OpenCode / Claude Code / Codex | Auto-scan local sessions | ✅ supported |
| ChatGPT | Official export (zip) → importer | ✅ supported |
| Claude | Official export (zip) → importer | ✅ supported |
| Doubao | Attach to your logged-in Chrome / Edge | ✅ supported |
| Gemini | Google Takeout → AI parses it | ⚠️ semi-automatic |
| DeepSeek / Kimi / Yuanbao / Qwen | Add an adapter | 🧩 planned |
| Any md / json / txt / zip | Drop into `00-inbox/chats/` | ✅ supported |

Full steps, risks and "last verified" dates: [`docs/PLATFORMS.md`](99-meta/tools/chatexport/docs/PLATFORMS.md).

```bash
python 99-meta/tools/chatexport/chatexport.py platforms
```

---

## How it works

```
① collect               ② normalize           ③ classify            ④ compile             ⑤ answer
local sessions     →    unified schema    →    personal info    →    self portrait    →    "who am I?"
official exports        dedupe / delta         reusable knowledge     decisions              "what would I choose?"
web sync                into inbox             skip trivia            playbooks / Q&A        with sources
manual drop
```

- **Collect**: `00-inbox/chats/` is the single entry point; any platform, any format.
- **Normalize**: local/official via `chatexport`, web via `web-sync`, anything else parsed by the AI.
- **Classify**: personal info / reusable knowledge / trivia.
- **Compile**: `60-wiki/self/` holds the portrait, decision patterns and voice samples.
- **Answer**: read the archive, rule out options, then answer — always with sources and confidence.

Design details: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

---

## Privacy & security

- **Data stays local.** The folder is the database; no upload, no telemetry.
- **The model reads your files.** Pick your provider in OpenCode and judge what you feed it.
- **Web sync is read-only and yours**: no cookie copying, no passwords, no other people's data;
  every connection needs a click on "Allow" in your browser.
- **Never push this folder to a public repo.** `.gitignore` excludes the inbox, archive, journal,
  identity/finance folders and browser profiles.

See [`SECURITY.md`](SECURITY.md).

---

## FAQ

**Do I need OpenCode?** The rules target any agent that can read/write files and run commands; OpenCode is the verified combo.
**Do I need an API key?** Yes — the model does the organizing; use your own provider.
**Won't this burn tokens?** Daily recording is light. The first import is the heavy part; start with the last 3 months.
**Can I use it as an Obsidian vault?** Yes, it's all Markdown.
**macOS / Linux?** The tools are Python; the one-click installer is Windows-only for now.

---

## Roadmap

v0.1 (now) · v0.2 adapters & more platforms · v0.3 macOS/Linux + GUI · v1.0 stable adapter spec.
See [`ROADMAP.md`](ROADMAP.md).

## Contributing

Adapters, doc fixes and bug reports are welcome. Read [`CONTRIBUTING.md`](CONTRIBUTING.md) first.
**Never** paste real conversations, cookies, tokens or personal data into issues or PRs.

## License

[MIT](LICENSE) · docs CC BY 4.0
