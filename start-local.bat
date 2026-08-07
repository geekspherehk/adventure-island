@echo off
cd /d %~dp0
if "%1"=="" (set PORT=10001) else (set PORT=%1)

set "PHP_BIN=%~dp0.tools\php\php.exe"
set "PHP_INI=%~dp0.tools\php\php-dev.ini"
if not exist "%PHP_BIN%" (
  for %%i in (php.exe) do set "PHP_BIN=%%~$PATH:i"
)
if not exist "%PHP_BIN%" (
  echo [ERROR] php.exe not found.
  pause
  exit /b 1
)

REM Kill leftover dev servers from previous runs (stale process on a port is the
REM most common cause of ERR_EMPTY_RESPONSE with no request log).
taskkill /f /im php.exe >nul 2>&1
taskkill /f /im python.exe >nul 2>&1

:findport
netstat -ano 2>nul | findstr /r ":%PORT% " >nul
if not errorlevel 1 (
  set /a PORT=PORT+1
  if %PORT% gtr 65534 (
    echo [ERROR] no free port found near %1.
    pause
    exit /b 1
  )
  goto findport
)

echo Using PHP: %PHP_BIN%
echo Starting local server at http://127.0.0.1:%PORT%
echo Keep this window open. Press Ctrl+C to stop.
"%PHP_BIN%" -c "%PHP_INI%" -S 127.0.0.1:%PORT% -t app/static dev_router.php
