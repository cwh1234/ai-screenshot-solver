@echo off
chcp 65001 >nul
echo ========================================
echo   DeepSeek 截图助手 - 开发模式
echo ========================================
echo.
cd /d "%~dp0"
python main.py
pause
