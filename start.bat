@echo off
title GymRetain AI Server
color 0B
cd /d "%~dp0"

echo ====================================================================
echo              STARTING GYMRETAIN AI SERVER
echo ====================================================================
echo.

if exist venv\Scripts\activate.bat (
    call venv\Scripts\activate.bat
)

where python >nul 2>nul
if %errorlevel% neq 0 (
    color 0C
    echo [ERROR] Python not found. Please install Python 3.11+ and add it to PATH.
    pause
    exit /b 1
)

start http://localhost:5000
python run.py
pause
