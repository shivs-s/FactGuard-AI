@echo off
echo Starting FactGuard-AI System...

:: Start Backend
echo Starting Backend...
start cmd /k "cd /d %~dp0 && .venv\Scripts\python.exe run_backend.py"

:: Ensure Backend has time to initialize
timeout /t 5 /nobreak >nul

:: Start Frontend
echo Starting Frontend...
start cmd /k "cd /d %~dp0\frontend && npm run dev"

echo FactGuard-AI System has been started in separate windows!
pause
