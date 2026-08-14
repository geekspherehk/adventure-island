# -*- coding: ascii -*-
"""Generate start-static.bat : pure static server (free mode, no PHP).
Output is ASCII + CRLF so Windows cmd never misinterprets it.
Default port 10001 (8000-8020 are often held by stale processes).
"""
content = (
    "@echo off\r\n"
    "cd /d %~dp0\r\n"
    'if "%1"=="" (set PORT=10001) else (set PORT=%1)\r\n'
    "\r\n"
    'set "PY="\r\n'
    'if exist "C:\\Users\\xuchx\\.workbuddy\\binaries\\python\\versions\\3.11.9\\python.exe" (\r\n'
    '  set "PY=C:\\Users\\xuchx\\.workbuddy\\binaries\\python\\versions\\3.11.9\\python.exe"\r\n'
    ")\r\n"
    'if not defined PY (\r\n'
    "  py --version >nul 2>&1\r\n"
    "  if not errorlevel 1 set \"PY=py\"\r\n"
    ")\r\n"
    'if not defined PY (\r\n'
    "  python --version >nul 2>&1\r\n"
    "  if not errorlevel 1 set \"PY=python\"\r\n"
    ")\r\n"
    'if not defined PY (\r\n'
    "  echo Python not found. Install Python 3.7 or use start-local.bat bundled PHP.\r\n"
    "  pause\r\n"
    "  exit /b 1\r\n"
    ")\r\n"
    "\r\n"
    "REM Kill leftover dev servers from previous runs.\r\n"
    "taskkill /f /im php.exe >nul 2>&1\r\n"
    "taskkill /f /im python.exe >nul 2>&1\r\n"
    "\r\n"
    ":findport\r\n"
    "netstat -ano 2>nul | findstr /r \":%PORT% \" >nul\r\n"
    "if not errorlevel 1 (\r\n"
    "  set /a PORT=PORT+1\r\n"
    "  if %PORT% gtr 65534 (\r\n"
    "    echo No free port found near %1.\r\n"
    "    pause\r\n"
    "    exit /b 1\r\n"
    "  )\r\n"
    "  goto findport\r\n"
    ")\r\n"
    "\r\n"
    "echo Using Python: %PY%\r\n"
    "echo Starting STATIC server FREE mode no PHP at http://127.0.0.1:%PORT%\r\n"
    "echo Keep this window open. Press Ctrl+C to stop.\r\n"
    '"%PY%" -m http.server %PORT% --bind 127.0.0.1 --directory app/static\r\n'
)

with open("start-static.bat", "w", newline="") as f:
    f.write(content)

b = open("start-static.bat", "rb").read()
print("bytes:", len(b))
print("CRLF lines:", b.count(b"\r\n"))
print("has BOM:", b[:3] == b"\xef\xbb\xbf")
print("non-ascii present:", any(x >= 0x80 for x in b))
