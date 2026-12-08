#!/bin/sh
# macOS / Linux：安装可选的 Node 工具，不修改系统环境。
set -eu
cd "$(dirname "$0")"
if ! command -v node >/dev/null 2>&1; then
  printf '%s\n' '请先安装 Node.js 22.19 或更新版本。'
  exit 1
fi
node -e 'const [a,b]=process.versions.node.split(".").map(Number); if(a<22 || (a===22 && b<19)) process.exit(1)' || {
  printf '%s\n' '需要 Node.js 22.19 或更新版本。'
  exit 1
}
npm ci --ignore-scripts --no-audit --no-fund
node bin/whoami.js setup
