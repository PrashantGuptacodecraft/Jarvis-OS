@echo off
cd /d "%~dp0"
py -3 -V >nul 2>&1
if errorlevel 1 (set "PY=python") else (set "PY=py -3")
if not exist .venv\Scripts\python.exe (
  %PY% -m venv .venv
  if errorlevel 1 goto fail
)
if not exist .env copy .env.example .env >nul
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto fail
echo Open http://127.0.0.1:8765 in Edge or Chrome (or configured port).
.venv\Scripts\python.exe run.py
pause
exit /b
:fail
echo Setup failed. Install Python 3.11 or newer and check your connection.
pause
exit /b 1
