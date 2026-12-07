<div align="center">

<img src="assets/logo.svg" alt="WhoAmI" width="88" />

# WhoAmI

**Make every AI know you.**

A personal record that belongs to you: local, readable, syncable — bound to no model.

[![License: MIT](https://img.shields.io/badge/License-MIT-2ea44f.svg)](LICENSE)
![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white)
![Platform](https://img.shields.io/badge/Platform-Windows%20beta-0078D6?logo=windows)

[Quick start](#quick-start) · [Data model](#the-data-model-is-the-product) · [Platforms](99-meta/tools/chatexport/docs/PLATFORMS.md) · [Architecture](docs/ARCHITECTURE.md) · [中文](README.md)

</div>

---

## The missing layer of memory for AI

You've used many AIs: ChatGPT, Claude, Gemini, Doubao, Kimi, plus local agents like OpenCode, Claude Code and Codex.
Each is smart. Each starts from zero with you — stateless models, walled platforms, finite context.

What's missing isn't a stronger model. It's **a model-agnostic layer of context that belongs to you**:
who you are, what you care about, which trade-offs you've made, how your health is, where you want to go next.

WhoAmI is that layer. It writes the facts about you into a **local archive that a human can read and any AI can read**,
and defines how a person should be described. **The schema is the product.**

> Chat history is just one way in.
> Change the AI, change the computer, change the decade — the archive stays.

---

## This is not a chat-exporter

| Chat exporters | WhoAmI |
|---|---|
| Goal: take your words away | Goal: keep **who you are** |
| Output: raw transcripts | Output: structured, sourced, correctable records |
| Tied to one platform's format | Platform-agnostic: Markdown + an explicit schema |
| One-off migration | A copy you keep maintaining |

---

## The data model is the product

Each layer answers a class of questions about a person:

| Layer | Directory | Answers | Write rule |
|---|---|---|---|
| Timeline | `10-journal/` | What I did, what happened | append-only |
| Identity & relations | `30-life/people/`, `identity/` | Who I am, who I'm close to | state + change log |
| Health | `20-health/` | What state my body is in | facts direct, inferences marked |
| Life & assets | `30-life/` | Where I live, what I own, how I handle money | state + change log |
| Goals & values | `35-plans/` | Where I want to go, what I value | record the user's own words |
| Decisions | `60-wiki/self/decisions.md` | Why I chose this, what I gave up | scene / options / trade-off / outcome |
| Voice | `60-wiki/self/voice.md` | How I actually talk | quotes + patterns |
| Self | `60-wiki/self/current.md` | Who I am in one page | monthly refresh + calibration |
| Knowledge | `60-wiki/` | What I've accumulated that's reusable | compile, link, archive |

Every fact carries **source, date and confidence**:

- ✅ confirmed by you
- 🔍 evidence (≥2 scenes/sources)
- ❓ inferred, unconfirmed
- ⬜ blank, to be interviewed

**That is what separates it from yet another notes app**: the AI cannot invent you. Without evidence, it must leave a blank.

---

## Works with any AI

- **Simple protocol**: plain Markdown + a directory convention. Any client that can read local files can read it.
- **Swap models freely**: today model A, tomorrow model B — the archive doesn't move.
- **Sync your own copy**: iCloud / Dropbox / Git / Syncthing, whatever you like.
- **No lock-in**: even if this repo disappears, your archive is still readable text.

---

## Features

- **Model-agnostic personal context** — one source of truth for every AI.
- **Two-layer recording** — facts land immediately; the readable journal is written when a topic ends.
- **Correctable** — say "that's wrong"; the correction is appended, history is never rewritten.
- **Many inputs** — chat history, official exports, web sync, manual drops: all just raw material.
- **Privacy-first** — a local folder; no server, no account, no telemetry.
- **Batteries-included rules** — first-run interview, import classification, answer style, privacy boundaries.

---

## Quick start

### Windows: double-click

1. Download the repo (`Code → Download ZIP`, or `git clone`).
2. Double-click **`install.cmd`** — installs Python (portable if needed) and dependencies, initializes the folder, detects OpenCode.
3. Double-click **`打开 WhoAmI.cmd`**, type **开始**.

### Manual

```bash
pip install -r requirements.txt
python 99-meta/tools/setup.py
```

Open the folder with [OpenCode](https://opencode.ai/docs/) and type **开始**.

### Try the demo

```bash
python 99-meta/tools/demo.py
```

Hand the `demo-*` files to the AI and say **导入演示数据**. It writes only `60-wiki/self/DEMO-profile.md`;
your real records stay untouched. Clean up with `python 99-meta/tools/demo.py --clean`.

---

## Supported platforms

| Source | How | Status |
|---|---|---|
| OpenCode / Claude Code / Codex | auto-scan local sessions | ✅ supported |
| ChatGPT | official export (zip) → importer | ✅ supported |
| Claude | official export (zip) → importer | ✅ supported |
| Doubao | attach to your logged-in Chrome / Edge | ✅ supported |
| Gemini | Google Takeout → AI parses it | ⚠️ semi-automatic |
| DeepSeek / Kimi / Yuanbao / Qwen | add an adapter | 🧩 planned |
| Any md / json / txt / zip | drop into `00-inbox/chats/` | ✅ supported |

Details and "last verified" dates: [`docs/PLATFORMS.md`](99-meta/tools/chatexport/docs/PLATFORMS.md).

---

## Architecture

```
input                normalize             classify              compile              use
local sessions  →    unified schema   →    health / life    →    self portrait   →    any AI reads
official export      dedupe / delta         plans / decisions      voice / Q&A         with sources
web sync             into inbox             journal / wiki         DEMO → real         + confidence
manual drop
```

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

---

## Privacy

- **Data stays local.** No upload, no telemetry.
- **The model reads your files** — pick your provider and judge what you feed it.
- **Web sync is read-only and yours** — no cookie copying, no passwords, no other people's data.
- **Never push this folder to a public repo.** `.gitignore` covers inbox, archive, journal, identity/finance and browser profiles.

See [`SECURITY.md`](SECURITY.md).

---

## FAQ

**Do I need OpenCode?** No — the rules target any agent that can read/write files and run commands.
**How is this different from an "AI memory" product?** They keep the memory; you keep this one.
**API key?** Yes, for the model that does the organizing.
**Obsidian?** Yes, it's all Markdown.
**macOS / Linux?** Python tools work; the one-click installer is Windows-only for now.

---

## Roadmap

v0.1 (now) · v0.2 adapters & more platforms · v0.3 macOS/Linux + GUI · v1.0 stable schema & adapter spec.
See [`ROADMAP.md`](ROADMAP.md).

## Contributing

See [`CONTRIBUTING.md`](CONTRIBUTING.md). Never paste real conversations, cookies or personal data into issues.

## License

[MIT](LICENSE) · docs CC BY 4.0
