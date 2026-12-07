@echo off
chcp 65001 >nul
cd /d "%~dp0"
python 99-meta\tools\setup.py %*
echo.
pause
