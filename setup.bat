@echo off
setlocal enabledelayedexpansion
title GymRetain AI -- Automated One-Click Setup
color 0A
cd /d "%~dp0"

echo ====================================================================
echo              GYMRETAIN AI - ONE-CLICK INSTALLER
echo ====================================================================
echo.

:: 1. Detect Python command or path
set "PY_CMD=python"
where python >nul 2>nul
if %errorlevel% equ 0 goto :PYTHON_FOUND

:: Try py launcher
where py >nul 2>nul
if %errorlevel% equ 0 (
    set "PY_CMD=py"
    goto :PYTHON_FOUND
)

:: Try common Windows Python install locations
if exist "%LocalAppData%\Programs\Python\Python312\python.exe" (
    set "PY_CMD=%LocalAppData%\Programs\Python\Python312\python.exe"
    set "PATH=%LocalAppData%\Programs\Python\Python312;%LocalAppData%\Programs\Python\Python312\Scripts;!PATH!"
    goto :PYTHON_FOUND
)
if exist "%LocalAppData%\Programs\Python\Python311\python.exe" (
    set "PY_CMD=%LocalAppData%\Programs\Python\Python311\python.exe"
    set "PATH=%LocalAppData%\Programs\Python\Python311;%LocalAppData%\Programs\Python\Python311\Scripts;!PATH!"
    goto :PYTHON_FOUND
)
if exist "C:\Python312\python.exe" (
    set "PY_CMD=C:\Python312\python.exe"
    set "PATH=C:\Python312;C:\Python312\Scripts;!PATH!"
    goto :PYTHON_FOUND
)
if exist "C:\Python311\python.exe" (
    set "PY_CMD=C:\Python311\python.exe"
    set "PATH=C:\Python311;C:\Python311\Scripts;!PATH!"
    goto :PYTHON_FOUND
)
if exist "%ProgramFiles%\Python312\python.exe" (
    set "PY_CMD=%ProgramFiles%\Python312\python.exe"
    set "PATH=%ProgramFiles%\Python312;%ProgramFiles%\Python312\Scripts;!PATH!"
    goto :PYTHON_FOUND
)

color 0C
echo [ERROR] Python is not installed or not added to your Windows PATH!
echo.
echo Please download and install 64-bit Python 3.12 from:
echo https://www.python.org/ftp/python/3.12.8/python-3.12.8-amd64.exe
echo.
echo IMPORTANT: In the installer, make sure to TICK:
echo [x] Add python.exe to PATH
echo.
pause
exit /b 1

:PYTHON_FOUND
echo [1/5] Python detected:
!PY_CMD! --version
echo.

:: Check 64-bit architecture
!PY_CMD! -c "import struct, sys; sys.exit(0 if struct.calcsize('P') * 8 == 64 else 1)"
if %errorlevel% neq 0 (
    color 0C
    echo [ERROR] 32-bit Python detected.
    echo Scikit-Learn and NumPy require 64-bit Python on Windows.
    echo Please install 64-bit Python 3.12:
    echo https://www.python.org/ftp/python/3.12.8/python-3.12.8-amd64.exe
    echo.
    pause
    exit /b 1
)

:: 2. Check and copy .env file
echo [2/5] Checking environment configuration...
if not exist .env (
    if exist .env.example (
        copy .env.example .env >nul
        echo [OK] Created .env from .env.example
    ) else (
        echo SECRET_KEY=musclevault-ai-super-secret-key-2024-change-in-production > .env
        echo DATABASE_URL=mysql+pymysql://root:@localhost:3306/gymretain_db >> .env
        echo FLASK_APP=run.py >> .env
        echo FLASK_ENV=development >> .env
        echo FLASK_DEBUG=1 >> .env
        echo GYM_NAME=MUSCLEVAULT FITNESS >> .env
        echo GYM_TAGLINE=Elite Strength, Conditioning and AI Retention Intelligence >> .env
        echo GYM_ADDRESS=Vault Tower, Prime Sector 18, Cyber City 400001 >> .env
        echo GYM_PHONE=+91 98765 43210 >> .env
        echo GYM_EMAIL=contact@musclevault.fit >> .env
        echo GYM_GSTIN=27AABCM9876V1ZT >> .env
        echo [OK] Created default .env configured for XAMPP MySQL.
    )
) else (
    echo [OK] .env already exists.
)
echo.

:: 3. Setup Virtual Environment
echo [3/5] Setting up Python Virtual Environment (venv)...
if not exist venv (
    echo Creating fresh virtual environment...
    !PY_CMD! -m venv venv
    if !errorlevel! neq 0 (
        color 0C
        echo [ERROR] Failed to create virtual environment.
        pause
        exit /b 1
    )
    echo [OK] Virtual environment created.
) else (
    echo [OK] Virtual environment found.
)

:: Activate virtual environment
call venv\Scripts\activate.bat
echo.

:: 4. Install dependencies with binary wheels preference & generous timeout
echo [4/5] Installing required packages from requirements.txt...
echo Installing project dependencies (please wait, this depends on internet speed)...
pip install --default-timeout=100 --prefer-binary -r requirements.txt
if %errorlevel% neq 0 (
    color 0E
    echo.
    echo [NOTICE] Retrying package install with pre-compiled binary preference...
    pip install --default-timeout=100 --only-binary :all: numpy scikit-learn pandas
    pip install --default-timeout=100 -r requirements.txt
    if !errorlevel! neq 0 (
        color 0C
        echo.
        echo [ERROR] Package installation failed.
        pause
        exit /b 1
    )
)
echo.
echo [OK] All Python dependencies installed successfully!
echo.

:: 5. Initialize Database & ML Model
echo [5/5] Connecting to XAMPP MySQL and initializing database...
python setup_database.py
if %errorlevel% neq 0 (
    color 0C
    echo.
    echo [ERROR] Database setup could not be completed.
    echo Please make sure XAMPP Control Panel is open and MySQL is started on port 3306.
    echo.
    pause
    exit /b 1
)

echo.
echo ====================================================================
echo                  INSTALLATION COMPLETE!
echo ====================================================================
echo.
echo  Access credentials:
echo    * Admin  : admin@gymretain.ai  /  admin123
echo    * Member : alex.j@email.com   /  member123
echo.
echo  To start the application anytime, just double-click: start.bat
echo ====================================================================
echo.

set /p START_NOW="Would you like to start GymRetain AI right now? (Y/N): "
if /i "%START_NOW%"=="Y" (
    echo Starting GymRetain AI...
    start http://localhost:5000
    python run.py
) else (
    echo.
    echo You can start the server anytime by running: start.bat
    echo.
    pause
)
