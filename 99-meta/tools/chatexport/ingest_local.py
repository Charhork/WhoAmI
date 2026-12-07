#!/usr/bin/env python3
"""兼容旧入口：转到 chatexport.py（新统一 CLI）。

旧用法：
    python ingest_local.py opencode --session ID
    python ingest_local.py opencode --all
    python ingest_local.py claude-code --limit 5
    python ingest_local.py codex --limit 5
新用法：
    python chatexport.py ingest <channel> [...]
"""
import os, sys, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
CLI = os.path.join(HERE, "chatexport.py")

if len(sys.argv) < 2:
    print(__doc__)
    sys.exit(0)

channel = sys.argv[1]
rest = sys.argv[2:]
cmd = [sys.executable, CLI, "ingest", channel] + rest
sys.exit(subprocess.call(cmd))
