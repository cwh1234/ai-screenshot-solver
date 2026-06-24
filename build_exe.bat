@echo off
chcp 65001 >nul
echo ========================================
echo   DeepSeek 截图助手 - 打包为 EXE
echo ========================================
echo.

REM 清理旧构建
if exist "dist" rmdir /s /q "dist"
if exist "build" rmdir /s /q "build"

echo [1/3] 安装依赖...
pip install -r requirements.txt

echo.
echo [2/3] 开始打包...
pyinstaller ^
    --onefile ^
    --console ^
    --name "DeepSeek截图助手" ^
    --add-data "templates;templates" ^
    --hidden-import=flask ^
    --hidden-import=pynput.keyboard ^
    --hidden-import=pynput.mouse ^
    --hidden-import=mss ^
    --hidden-import=PIL ^
    --hidden-import=openai ^
    --hidden-import=keyboard ^
    --hidden-import=keyboard._keyboard_event ^
    --hidden-import=json ^
    --hidden-import=uuid ^
    main.py

echo.
echo [3/3] 打包完成!
echo.
echo 可执行文件位置: dist\DeepSeek截图助手.exe
echo.
pause
