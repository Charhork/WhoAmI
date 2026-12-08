@echo off
chcp 65001 >nul
cd /d "%~dp0"
where node >nul 2>nul
if errorlevel 1 (
  echo 未找到 Node.js。请先安装 Node.js 18 或更新版本，然后重新打开。
  pause
  exit /b 1
)
node -e "if (Number(process.versions.node.split('.')[0]) ^< 18) process.exit(1)"
if errorlevel 1 (
  echo Node.js 版本过低，请安装 Node.js 18 或更新版本。
  pause
  exit /b 1
)
echo 正在启动 WhoAmI，关闭此窗口或按 Ctrl+C 即可停止服务。
node app\server.js --open
echo 服务已停止。
pause
