@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\pythonw.exe" (
    start "" ".venv\Scripts\pythonw.exe" -m src.app
) else (
    echo Virtual environment not found. Run setup.bat first.
    pause
)
