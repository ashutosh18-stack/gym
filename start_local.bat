@echo off
setlocal enabledelayedexpansion
title MuscleVault GymRetain AI -- Local Server
color 0B
cd /d "%~dp0"

echo ====================================================================
echo        MUSCLEVAULT FITNESS -- LOCAL SERVER (HTTP://LOCALHOST:5000)
echo ====================================================================
echo.

:: 1. Auto-start XAMPP MySQL if port 3306 or 3307 is not listening
netstat -ano | findstr ":3306" >nul 2>nul
if %errorlevel% neq 0 (
    netstat -ano | findstr ":3307" >nul 2>nul
    if !errorlevel! neq 0 (
        if exist "C:\xampp\mysql\bin\mysqld.exe" (
            echo [*] Starting local XAMPP MySQL server...
            start "" /b "C:\xampp\mysql\bin\mysqld.exe" --defaults-file="C:\xampp\mysql\bin\my.ini" --standalone
            timeout /t 2 /nobreak >nul
        )
    )
)

:: 2. Activate Virtual Environment
if exist venv\Scripts\activate.bat (
    call venv\Scripts\activate.bat
)

:: 3. Check Python
where python >nul 2>nul
if %errorlevel% neq 0 (
    color 0C
    echo [ERROR] Python not found. Please run setup.bat first or install Python.
    pause
    exit /b 1
)

echo [*] Opening local browser at http://localhost:5000 ...
start http://localhost:5000
echo [*] Starting Flask server...
echo.
python run.py

if %errorlevel% neq 0 (
    echo.
    echo [NOTICE] Server stopped.
    pause
)
