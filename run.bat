@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\pythonw.exe" (
    echo ClipStack is not installed yet. Run setup.bat first.
    pause
    exit /b 1
)
wscript.exe //B //NoLogo "%~dp0run.vbs"
exit /b 0
