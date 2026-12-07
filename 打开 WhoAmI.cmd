@echo off
chcp 65001 >nul
cd /d "%~dp0"
where opencode >nul 2>nul
if %errorlevel%==0 (
  opencode
  goto :eof
)
if exist "%~dp0runtime\opencode\opencode.exe" (
  "%~dp0runtime\opencode\opencode.exe"
  goto :eof
)
echo.
echo OpenCode was not found. Run install.cmd first, or install from https://opencode.ai/docs/
echo This shortcut is for OpenCode. To use Codex or another AI app, open this folder in that app.
echo.
pause
