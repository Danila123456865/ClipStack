@echo off
setlocal
cd /d "%~dp0"
title ClipStack - Build EXE

if not exist ".venv\Scripts\python.exe" (
    echo Run setup.bat first.
    pause
    exit /b 1
)

echo Installing PyInstaller...
.venv\Scripts\python.exe -m pip install --upgrade pyinstaller
if errorlevel 1 goto :failed

echo Building ClipStack.exe...
.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --onefile --windowed --name ClipStack --icon "assets\clipstack.ico" --add-data "assets\clipstack.ico;assets" main.py
if errorlevel 1 goto :failed

echo.
echo Build complete: dist\ClipStack.exe
echo You can pin dist\ClipStack.exe to the taskbar.
pause
exit /b 0

:failed
echo.
echo ERROR: EXE build failed. Review the messages above.
pause
exit /b 1
