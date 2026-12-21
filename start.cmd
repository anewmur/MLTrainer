@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  python -m venv .venv
  if errorlevel 1 goto error
)
".venv\Scripts\python.exe" -c "import fastapi,uvicorn,yaml,markdown_it,sqlite3,pydantic; assert hasattr(sqlite3.Connection,'serialize') and hasattr(pydantic.BaseModel,'model_dump_json')" 2>nul
if errorlevel 1 (
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt
  if errorlevel 1 goto error
)
".venv\Scripts\python.exe" -X utf8 launch.py
if not errorlevel 1 exit /b 0
:error
echo Check Python 3.11+ and the messages above.
pause
exit /b 1
