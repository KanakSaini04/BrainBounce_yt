@echo off
cd /d "%~dp0"
set PY312=C:\Users\kanak\AppData\Local\Programs\Python\Python312\python.exe
if not exist "%PY312%" set PY312=python
if not exist ".venv\Scripts\python.exe" (
    "%PY312%" -m venv .venv
)
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt
echo Setup complete. Run run_app.bat to launch AiVideo Studio.
pause
