@echo off
echo ===================================================
echo Starting LeetCode AI Solver Backend Server...
echo ===================================================

cd /d "%~dp0"

if not exist "backend" (
    echo [-] Error: 'backend' directory not found. Make sure you run this script from the project root.
    pause
    exit /b 1
)

cd backend

:: Check if Python is installed
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [-] Error: Python is not installed or not in your PATH. Please install Python.
    pause
    exit /b 1
)

:: Create virtual environment if it doesn't exist
if not exist "venv" (
    echo [*] Creating Python virtual environment (venv)...
    python -m venv venv
    if %errorlevel% neq 0 (
        echo [-] Failed to create virtual environment.
        pause
        exit /b 1
    )
)

:: Install requirements directly using official PyPI and direct interpreter execution path
echo [*] Installing dependencies from official PyPI (bypassing local offline index)...
venv\Scripts\python.exe -m pip install -r requirements.txt --index-url https://pypi.org/simple
if %errorlevel% neq 0 (
    echo [-] Failed to install dependencies.
    pause
    exit /b 1
)

:: Check for .env file
if not exist ".env" (
    if exist "..\.env" (
        echo [*] Copying .env from root directory...
        copy "..\.env" ".env"
    ) else (
        echo [!] Warning: .env file not found in 'backend/' or root.
        echo [!] Creating template '.env' file.
        echo GEMINI_API_KEY=your_gemini_api_key_here > .env
        echo [!] Created 'backend\.env'. PLEASE EDIT IT and paste your actual Gemini API Key!
        notepad .env
    )
)

:: Start the server using virtual environment python executable directly
echo.
echo [+] Setup complete! Starting FastAPI Server on http://127.0.0.1:8000
echo [+] Keep this window open while using the Chrome Extension.
echo.
venv\Scripts\python.exe server.py

pause
