#!/bin/sh
cd "$(dirname "$0")" || exit 1
if ! command -v node >/dev/null 2>&1; then
  printf '%s\n' '未找到 Node.js，请先安装 Node.js 18 或更新版本。'
  read -r ignored
  exit 1
fi
if ! node -e 'if (Number(process.versions.node.split(".")[0]) < 18) process.exit(1)'; then
  printf '%s\n' 'Node.js 版本过低，请安装 Node.js 18 或更新版本。'
  read -r ignored
  exit 1
fi
printf '%s\n' '正在启动 WhoAmI，关闭此窗口或按 Ctrl+C 即可停止服务。'
node app/server.js --open
printf '%s\n' '服务已停止。'
