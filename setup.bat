@echo off
setlocal
cd /d "%~dp0"
title ClipStack - Setup

echo.
echo  ClipStack setup
 echo ========================
echo.

if exist ".venv\Scripts\python.exe" (
    echo Existing virtual environment found.
) else (
    echo Creating Python 3.14 virtual environment...
    py -3.14 -m venv .venv
    if errorlevel 1 (
        echo.
        echo ERROR: Python 3.14 was not found or the environment could not be created.
        echo Install Python 3.14 and enable the Python Launcher, then run setup.bat again.
        pause
        exit /b 1
    )
)

echo.
echo Installing required packages...
.venv\Scripts\python.exe -m pip install --upgrade pip
if errorlevel 1 goto :failed
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto :failed

echo.
echo Setup complete. You can now double-click run.vbs.
echo.
pause
exit /b 0

:failed
echo.
echo ERROR: Package installation failed. Check your internet connection and try again.
pause
exit /b 1
