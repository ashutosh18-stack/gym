@echo off
setlocal enabledelayedexpansion
title MuscleVault GymRetain AI -- Live HTTPS Cloudflare Server
color 0A
cd /d "%~dp0"

echo ====================================================================
echo        MUSCLEVAULT FITNESS -- GYMRETAIN AI LIVE CLOUDFLARE
echo ====================================================================
echo.
echo Starting GymRetain AI locally with Cloudflare Secure HTTPS Tunnel...
echo.

:: 1. Auto-start XAMPP MySQL if port 3306 or 3307 is not listening
netstat -ano | findstr ":3306" >nul 2>nul
if %errorlevel% neq 0 (
    netstat -ano | findstr ":3307" >nul 2>nul
    if !errorlevel! neq 0 (
        if exist "C:\xampp\mysql\bin\mysqld.exe" (
            echo [*] Starting XAMPP MySQL server...
            start "" /b "C:\xampp\mysql\bin\mysqld.exe" --defaults-file="C:\xampp\mysql\bin\my.ini" --standalone
            timeout /t 2 /nobreak >nul
        )
    )
)

:: 2. Detect Python or venv and run
if exist venv\Scripts\activate.bat (
    call venv\Scripts\activate.bat
    python run_live.py
) else if exist "%LocalAppData%\Programs\Python\Python312\python.exe" (
    "%LocalAppData%\Programs\Python\Python312\python.exe" run_live.py
) else if exist "C:\Python312\python.exe" (
    "C:\Python312\python.exe" run_live.py
) else (
    python run_live.py
)

if %errorlevel% neq 0 (
    echo.
    echo [NOTICE] Process ended.
    pause
)
