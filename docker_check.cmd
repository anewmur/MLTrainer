@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Run start.cmd first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -X utf8 docker_check.py
pause
