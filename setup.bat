@echo off
setlocal enabledelayedexpansion
title MuscleVault GymRetain AI -- Automated One-Click Setup
color 0A
cd /d "%~dp0"

echo ====================================================================
echo        MUSCLEVAULT FITNESS -- ALL-IN-ONE SYSTEM SETUP INSTALL
echo ====================================================================
echo.
echo This installer will automatically configure everything needed to run:
echo   [1] Check 64-bit Python 3.10+ installation
echo   [2] Set up environment configuration (.env)
echo   [3] Create isolated Python Virtual Environment (venv)
echo   [4] Install all required dependencies from requirements.txt
echo   [5] Download Cloudflare tunnel binary (cloudflared.exe)
echo   [6] Connect to XAMPP MySQL and initialize database & AI model
echo   [7] Seed 30 demo athletes with realistic attendance & risk analytics
echo.
echo ====================================================================
echo.

:: 1. Detect Python command or path
set "PY_CMD=python"
where python >nul 2>nul
if %errorlevel% equ 0 goto :PYTHON_FOUND

where py >nul 2>nul
if %errorlevel% equ 0 (
    set "PY_CMD=py"
    goto :PYTHON_FOUND
)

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

color 0C
echo [ERROR] Python 64-bit is not installed or not added to your Windows PATH!
echo.
echo Please download and install 64-bit Python 3.12 from:
echo https://www.python.org/ftp/python/3.12.8/python-3.12.8-amd64.exe
echo.
echo IMPORTANT: During Python installation, make sure to TICK:
echo   [x] Add python.exe to PATH
echo.
pause
exit /b 1

:PYTHON_FOUND
echo [Step 1/7] Python detected:
!PY_CMD! --version
echo.

:: Verify 64-bit Python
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
echo [Step 2/7] Checking environment configuration (.env)...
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
echo [Step 3/7] Setting up Python Virtual Environment (venv)...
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

call venv\Scripts\activate.bat
echo.

:: 4. Install dependencies
echo [Step 4/7] Installing dependencies from requirements.txt...
pip install --upgrade pip >nul 2>nul
pip install --default-timeout=100 --prefer-binary -r requirements.txt
if %errorlevel% neq 0 (
    color 0E
    echo.
    echo [NOTICE] Retrying package install with pre-compiled binary preference...
    pip install --default-timeout=100 --only-binary :all: numpy scikit-learn pandas
    pip install --default-timeout=100 -r requirements.txt
    if !errorlevel! neq 0 (
        color 0C
        echo [ERROR] Package installation failed.
        pause
        exit /b 1
    )
)
echo [OK] All Python dependencies installed successfully!
echo.

:: 5. Ensure cloudflared.exe exists
echo [Step 5/7] Checking Cloudflare Tunnel binary (cloudflared.exe)...
if not exist cloudflared.exe (
    echo Downloading cloudflared.exe for Live HTTPS Quick Tunnel (approx 50MB)...
    python -c "import urllib.request; urllib.request.urlretrieve('https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe', 'cloudflared.exe')"
    if exist cloudflared.exe (
        echo [OK] cloudflared.exe downloaded and ready.
    ) else (
        echo [NOTICE] Could not download cloudflared.exe right now. It will auto-download on first live run.
    )
) else (
    echo [OK] cloudflared.exe already present.
)
echo.

:: 6. Auto-start XAMPP MySQL if needed & Initialize DB
echo [Step 6/7] Connecting to XAMPP MySQL and initializing database...
netstat -ano | findstr ":3306" >nul 2>nul
if %errorlevel% neq 0 (
    if exist "C:\xampp\mysql\bin\mysqld.exe" (
        echo [*] Starting local XAMPP MySQL server...
        start "" /b "C:\xampp\mysql\bin\mysqld.exe" --defaults-file="C:\xampp\mysql\bin\my.ini" --standalone
        timeout /t 3 /nobreak >nul
    )
)

python setup_database.py
if %errorlevel% neq 0 (
    color 0C
    echo.
    echo [ERROR] Database setup could not be completed.
    echo Please ensure XAMPP is installed and MySQL is running on port 3306.
    echo.
    pause
    exit /b 1
)
echo.

:: 7. Seed 30 demo members
echo [Step 7/7] Seeding initial 30 gym members with analytics & attendance...
python seed_members.py
echo.

echo ====================================================================
echo                   ALL SETUP COMPLETED SUCCESSFULLY!
echo ====================================================================
echo.
echo  Default Login Credentials:
echo    * Admin  : admin@gymretain.ai  /  admin123
echo    * Member : alex.j@email.com   /  member123
echo.
echo  RUN FILES CREATED FOR YOU:
echo    ----------------------------------------------------------------
echo    1. start_live.bat   ^<-- RUN LIVE (CLOUDFLARE HTTPS) + LOCAL
echo                             Accessible on mobile, other laptops & anywhere!
echo.
echo    2. start_local.bat  ^<-- RUN LOCAL ONLY
echo                             Runs locally at http://localhost:5000
echo    ----------------------------------------------------------------
echo.

set /p RUN_CHOICE="Choose: [1] Start Live + Local  [2] Start Local Only  [3] Exit: "
if "%RUN_CHOICE%"=="1" (
    start_live.bat
) else if "%RUN_CHOICE%"=="2" (
    start_local.bat
) else (
    echo.
    echo You can double-click start_live.bat or start_local.bat anytime!
    pause
)
