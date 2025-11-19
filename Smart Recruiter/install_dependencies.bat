@echo off
echo ========================================
echo Installing Smart Recruiter Dependencies
echo ========================================
echo.

REM Upgrade pip first
python -m pip install --upgrade pip

echo.
echo Installing required packages...
echo.

REM Install/upgrade all dependencies from requirements.txt
pip install --upgrade -r requirements.txt

echo.
echo ========================================
echo Installation Complete!
echo ========================================
echo.
echo You can now run the application with:
echo python app.py
echo.
pause
