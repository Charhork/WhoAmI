#!/bin/sh
# macOS / Linux：使用项目内虚拟环境，不修改系统 Python。
set -eu
cd "$(dirname "$0")"
if ! command -v python3 >/dev/null 2>&1; then
  printf '%s\n' '需要先安装 Python 3.9 或更新版本，并确保 python3 可用。'
  exit 1
fi
python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else "需要 Python 3.9 或更新版本。")'
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python 99-meta/tools/setup.py
printf '\n%s\n' '安装完成。后续运行工具请使用 .venv/bin/python，或先执行 source .venv/bin/activate。'
