@echo off
title GymRetain AI -- Automated One-Click Setup
color 0A
cd /d "%~dp0"

echo ====================================================================
echo              GYMRETAIN AI - ONE-CLICK INSTALLER
echo ====================================================================
echo.

:: 1. Check Python installation
where python >nul 2>nul
if %errorlevel% neq 0 (
    color 0C
    echo [ERROR] Python is not installed or not added to your Windows PATH!
    echo.
    echo Please install Python 3.11 or higher from:
    echo https://www.python.org/downloads/
    echo IMPORTANT: Make sure to check "Add Python to PATH" during installation.
    echo.
    pause
    exit /b 1
)

echo [1/5] Python detected:
python --version
echo.

:: 2. Check and copy .env file
echo [2/5] Checking environment configuration (.env)...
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
        echo GYM_TAGLINE=Elite Strength, Conditioning ^& AI Retention Intelligence >> .env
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
    echo Creating virtual environment...
    python -m venv venv
    if %errorlevel% neq 0 (
        color 0C
        echo [ERROR] Failed to create virtual environment!
        pause
        exit /b 1
    )
    echo [OK] Virtual environment created.
) else (
    echo [OK] Virtual environment 'venv' already exists.
)

:: Activate virtual environment
call venv\Scripts\activate.bat
echo.

:: 4. Install Dependencies
echo [4/5] Installing required packages from requirements.txt...
echo This may take 1-2 minutes on first run. Please wait...
pip install -r requirements.txt --quiet
if %errorlevel% neq 0 (
    color 0C
    echo [ERROR] Package installation failed! Check your internet connection.
    pause
    exit /b 1
)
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
echo  To start the application anytime in the future, just double-click:
echo    start.bat
echo.
echo ====================================================================
echo.

set /p START_NOW="Would you like to start GymRetain AI right now? (Y/N): "
if /i "%START_NOW%"=="Y" (
    echo Starting GymRetain AI...
    start http://localhost:5000
    python run.py
) else (
    echo.
    echo You can start the server whenever you are ready by running: start.bat
    echo.
    pause
)
