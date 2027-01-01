@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  py -3 -m venv .venv || python -m venv .venv || goto fail
)
.venv\Scripts\python.exe -m pip install -r requirements.txt || goto fail
call npm.cmd ci || goto fail
call npm.cmd run build || goto fail
echo Open http://127.0.0.1:8000 in your browser after startup.
.venv\Scripts\python.exe -m uvicorn app:app
exit /b
:fail
echo Check Python 3.12 and Node.js 22.12 or newer are on PATH.
pause
exit /b 1
