#!/usr/bin/env bash
cd "$(dirname "$0")" || exit 1
python3 99-meta/tools/setup.py "$@"
