@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Run start-windows.bat first to create the environment.
  pause
  exit /b 1
)
.venv\Scripts\python.exe -m pip install -r requirements-optional.txt
pause
