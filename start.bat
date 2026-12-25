@echo off
rem One-click local dev launcher for CartCompare (Windows).
rem Backend: http://127.0.0.1:8000  Frontend: http://127.0.0.1:5173
setlocal
set "ROOT=%~dp0"

if not exist "%ROOT%backend\.venv\Scripts\python.exe" (
  echo [CartCompare] backend\.venv not found. See README.md to create it first.
  pause
  exit /b 1
)
if not exist "%ROOT%frontend\node_modules" (
  echo [CartCompare] frontend\node_modules not found. Run "npm install" in frontend first.
  pause
  exit /b 1
)

start "CartCompare Backend" /D "%ROOT%backend" cmd /k ".venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000"
start "CartCompare Frontend" /D "%ROOT%frontend" cmd /k "npm run dev -- --host 127.0.0.1"

timeout /t 4 /nobreak >nul
start "" "http://127.0.0.1:5173/"
endlocal
