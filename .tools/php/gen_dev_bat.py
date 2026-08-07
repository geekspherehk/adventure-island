# -*- coding: ascii -*-
"""Generate start-dev.bat : Python dev server (static + /api via php-cgi).
Most reliable local option -- serves the game AND handles admin login/approve
without depending on php -S. Output is ASCII + CRLF. Default port 10001.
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
    "  echo Python not found. Install Python 3.7 or edit this bat to point to python.exe.\r\n"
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
    "echo Starting DEV server static plus API at http://127.0.0.1:%PORT%\r\n"
    "echo Use 127.0.0.1 NOT localhost. Keep window open. Ctrl+C to stop.\r\n"
    '"%PY%" dev_server.py %PORT%\r\n'
)

with open("start-dev.bat", "w", newline="") as f:
    f.write(content)

b = open("start-dev.bat", "rb").read()
print("bytes:", len(b))
print("CRLF lines:", b.count(b"\r\n"))
print("has BOM:", b[:3] == b"\xef\xbb\xbf")
print("non-ascii present:", any(x >= 0x80 for x in b))
