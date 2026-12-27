@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\pythonw.exe" (
    start "" ".venv\Scripts\pythonw.exe" -m app.app
) else (
    echo Virtual environment not found. Run setup.bat first.
    pause
)
