@echo off
cls
echo ========================================
echo   SMART RECRUITER APPLICATION
echo ========================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH!
    echo.
    echo Please install Python 3.11 or higher from:
    echo https://www.python.org/downloads/
    echo.
    echo IMPORTANT: During installation, check "Add Python to PATH"
    echo.
    pause
    exit /b 1
)

echo [OK] Python found!
python --version
echo.

REM Check if pip is available
python -m pip --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] pip is not available!
    echo.
    pause
    exit /b 1
)

echo [OK] pip found!
echo.

REM Install/Update dependencies
echo ========================================
echo Installing dependencies...
echo ========================================
echo.
python -m pip install --upgrade pip --quiet
python -m pip install -r requirements.txt --quiet

if errorlevel 1 (
    echo.
    echo [ERROR] Failed to install dependencies!
    echo Please check your internet connection and try again.
    echo.
    pause
    exit /b 1
)

echo.
echo [OK] All dependencies installed successfully!
echo.

REM Create necessary folders
if not exist "instance" mkdir instance
if not exist "uploads" mkdir uploads

echo ========================================
echo Starting Flask Application...
echo ========================================
echo.
echo Application will be available at:
echo.
echo    http://localhost:5000
echo.
echo Default Login Credentials:
echo    WPP Portal - Username: wppmedia  Password: password@123
echo    TCS Portal - Username: tcshiring  Password: password@123
echo.
echo Press Ctrl+C to stop the server
echo ========================================
echo.

REM Start the application
python app.py

REM If app exits, pause to show any errors
echo.
echo ========================================
echo Application stopped.
echo ========================================
pause
