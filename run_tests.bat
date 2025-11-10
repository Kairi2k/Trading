@echo off
REM Trading Analysis System - Run Tests (Windows)

echo ======================================================================
echo Trading Analysis System - Test Suite
echo ======================================================================
echo.

REM Activate virtual environment (if exists)
if exist venv\Scripts\activate.bat (
    echo Activating virtual environment...
    call venv\Scripts\activate.bat
)

echo.
echo Running verification checks...
echo.
python verify_setup.py

echo.
echo.
echo Running unit tests...
echo.
python test_upgrades.py

if errorlevel 1 (
    echo.
    echo [ERROR] Some tests failed!
    pause
    exit /b 1
)

echo.
echo ======================================================================
echo All tests passed!
echo ======================================================================
echo.

pause
