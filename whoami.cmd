@echo off
chcp 65001 >nul
cd /d "%~dp0"
where node >nul 2>&1
if errorlevel 1 (
  echo 请先安装 Node.js 22.19 或更新版本，然后重新打开。
  pause
  exit /b 1
)
where npm >nul 2>&1
if errorlevel 1 (
  echo 未找到 npm，请重新安装包含 npm 的 Node.js。
  pause
  exit /b 1
)
node -e "const [a,b]=process.versions.node.split('.').map(Number); if(a<22 || (a===22 && b<19)) process.exit(1)"
if errorlevel 1 (
  echo 需要 Node.js 22.19 或更新版本。
  pause
  exit /b 1
)
call npm start
set "WHOAMI_LAUNCH_EXIT=%errorlevel%"
if not "%WHOAMI_LAUNCH_EXIT%"=="0" (
  echo.
  echo 启动失败，请查看上方提示。
  pause
)
exit /b %WHOAMI_LAUNCH_EXIT%
