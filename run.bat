@echo off
setlocal
cd /d "%~dp0"

where python >nul 2>&1
if errorlevel 1 (
    echo [!] Python not found in PATH. Install Python 3.9+ and try again.
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo [first run] creating venv and installing dependencies...
    python -m venv .venv
    if errorlevel 1 (
        echo [!] failed to create venv
        pause
        exit /b 1
    )
    ".venv\Scripts\python.exe" -m pip install -q --upgrade pip
    ".venv\Scripts\python.exe" -m pip install -q -r requirements.txt
)

rem canvas is 80x24, leave a little room for the border
mode con cols=81 lines=26 >nul 2>&1

".venv\Scripts\python.exe" drift.py %*

echo.
echo [done]
pause