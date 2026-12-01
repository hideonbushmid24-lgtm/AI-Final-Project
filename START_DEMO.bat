@echo off
setlocal
cd /d "%~dp0"

if exist "%~dp0.venv\Scripts\pythonw.exe" (
    start "" "%~dp0.venv\Scripts\pythonw.exe" "%~dp0demo_launcher.py"
) else (
    py -3 "%~dp0demo_launcher.py"
)

endlocal
