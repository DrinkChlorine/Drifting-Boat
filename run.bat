@echo off
setlocal
cd /d "%~dp0"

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

rem The canvas adapts to the terminal, so no fixed window size is needed.
rem Classic conhost still honours this and opens at a sensible minimum.
mode con cols=81 lines=26 >nul 2>&1

".venv\Scripts\python.exe" drift.py %*

echo.
echo [done]
pause
