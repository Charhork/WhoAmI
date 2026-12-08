#!/bin/sh
cd "$(dirname "$0")" || exit 1
if ! command -v node >/dev/null 2>&1 || ! command -v npm >/dev/null 2>&1; then
  printf '%s\n' '请先安装包含 npm 的 Node.js 22.19 或更新版本。'
  printf '%s' '按回车关闭窗口。'
  read -r ignored || true
  exit 1
fi
if ! node -e 'const [a,b]=process.versions.node.split(".").map(Number); if(a<22 || (a===22 && b<19)) process.exit(1)'; then
  printf '%s\n' '需要 Node.js 22.19 或更新版本。'
  printf '%s' '按回车关闭窗口。'
  read -r ignored || true
  exit 1
fi
npm start
status=$?
if [ "$status" -ne 0 ]; then
  printf '%s\n' '启动失败，请查看上方提示。'
  printf '%s' '按回车关闭窗口。'
  read -r ignored || true
fi
exit "$status"
