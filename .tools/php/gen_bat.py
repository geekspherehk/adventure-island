# -*- coding: ascii -*-
"""Generate start-local.bat : PHP dev server (paid mode + admin).
Output is ASCII + CRLF so Windows cmd never misinterprets it.
Default port 10001 (8000-8020 are often held by stale php/python processes).
"""
content = (
    "@echo off\r\n"
    "cd /d %~dp0\r\n"
    'if "%1"=="" (set PORT=10001) else (set PORT=%1)\r\n'
    "\r\n"
    'set "PHP_BIN=%~dp0.tools\\php\\php.exe"\r\n'
    'set "PHP_INI=%~dp0.tools\\php\\php-dev.ini"\r\n'
    'if not exist "%PHP_BIN%" (\r\n'
    '  for %%i in (php.exe) do set "PHP_BIN=%%~$PATH:i"\r\n'
    ")\r\n"
    'if not exist "%PHP_BIN%" (\r\n'
    "  echo [ERROR] php.exe not found.\r\n"
    "  pause\r\n"
    "  exit /b 1\r\n"
    ")\r\n"
    "\r\n"
    "REM Kill leftover dev servers from previous runs (stale process on a port is the\r\n"
    "REM most common cause of ERR_EMPTY_RESPONSE with no request log).\r\n"
    "taskkill /f /im php.exe >nul 2>&1\r\n"
    "taskkill /f /im python.exe >nul 2>&1\r\n"
    "\r\n"
    ":findport\r\n"
    "netstat -ano 2>nul | findstr /r \":%PORT% \" >nul\r\n"
    "if not errorlevel 1 (\r\n"
    "  set /a PORT=PORT+1\r\n"
    "  if %PORT% gtr 65534 (\r\n"
    "    echo [ERROR] no free port found near %1.\r\n"
    "    pause\r\n"
    "    exit /b 1\r\n"
    "  )\r\n"
    "  goto findport\r\n"
    ")\r\n"
    "\r\n"
    "echo Using PHP: %PHP_BIN%\r\n"
    "echo Starting local server at http://127.0.0.1:%PORT%\r\n"
    "echo Keep this window open. Press Ctrl+C to stop.\r\n"
    '"%PHP_BIN%" -c "%PHP_INI%" -S 127.0.0.1:%PORT% -t app/static dev_router.php\r\n'
)

with open("start-local.bat", "w", newline="") as f:
    f.write(content)

b = open("start-local.bat", "rb").read()
print("bytes:", len(b))
print("CRLF lines:", b.count(b"\r\n"))
print("has BOM:", b[:3] == b"\xef\xbb\xbf")
print("non-ascii present:", any(x >= 0x80 for x in b))
