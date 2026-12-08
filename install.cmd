@echo off
chcp 65001 >nul
cd /d "%~dp0"
where node >nul 2>&1
if errorlevel 1 (
  echo 请先安装 Node.js 22.19 或更新版本。
  pause
  exit /b 1
)
node -e "const [a,b]=process.versions.node.split('.').map(Number); if(a<22 || (a===22 && b<19)) process.exit(1)"
if errorlevel 1 (
  echo 需要 Node.js 22.19 或更新版本。
  pause
  exit /b 1
)
call npm ci --ignore-scripts --no-audit --no-fund
if errorlevel 1 (
  echo 安装依赖失败，请检查 Node.js 和网络连接。
  pause
  exit /b 1
)
node bin/whoami.js setup
set "WHOAMI_INSTALL_EXIT=%errorlevel%"
echo.
pause
exit /b %WHOAMI_INSTALL_EXIT%
