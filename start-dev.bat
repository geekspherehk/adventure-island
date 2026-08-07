@echo off
cd /d %~dp0
if "%1"=="" (set PORT=10001) else (set PORT=%1)

set "PY="
if exist "C:\Users\xuchx\.workbuddy\binaries\python\versions\3.11.9\python.exe" (
  set "PY=C:\Users\xuchx\.workbuddy\binaries\python\versions\3.11.9\python.exe"
)
if not defined PY (
  py --version >nul 2>&1
  if not errorlevel 1 set "PY=py"
)
if not defined PY (
  python --version >nul 2>&1
  if not errorlevel 1 set "PY=python"
)
if not defined PY (
  echo Python not found. Install Python 3.7 or edit this bat to point to python.exe.
  pause
  exit /b 1
)

REM Kill leftover dev servers from previous runs.
taskkill /f /im php.exe >nul 2>&1
taskkill /f /im python.exe >nul 2>&1

:findport
netstat -ano 2>nul | findstr /r ":%PORT% " >nul
if not errorlevel 1 (
  set /a PORT=PORT+1
  if %PORT% gtr 65534 (
    echo No free port found near %1.
    pause
    exit /b 1
  )
  goto findport
)

echo Using Python: %PY%
echo Starting DEV server static plus API at http://127.0.0.1:%PORT%
echo Use 127.0.0.1 NOT localhost. Keep window open. Ctrl+C to stop.
"%PY%" dev_server.py %PORT%
