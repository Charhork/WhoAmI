@echo off
chcp 65001 >nul
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0system\tools\install.ps1" %*
set "WHOAMI_INSTALL_EXIT=%errorlevel%"
echo.
pause
exit /b %WHOAMI_INSTALL_EXIT%
