@echo off
REM Trading Analysis System - Start Dashboard (Windows)

echo ======================================================================
echo Trading Analysis System - Dashboard Launcher
echo ======================================================================
echo.

REM Activate virtual environment (if exists)
if exist venv\Scripts\activate.bat (
    echo Activating virtual environment...
    call venv\Scripts\activate.bat
)

echo.
echo Select Dashboard Type:
echo 1) Streamlit Dashboard (Interactive, recommended)
echo 2) Flask API Backend
echo 3) Both (Flask API + Streamlit)
echo.

set /p choice="Enter choice (1-3): "

if "%choice%"=="1" (
    echo.
    echo Starting Streamlit Dashboard...
    echo Open your browser to: http://localhost:8501
    echo.
    streamlit run streamlit_dashboard.py
) else if "%choice%"=="2" (
    echo.
    echo Starting Flask API Backend...
    echo API will be available at: http://localhost:5000
    echo.
    python dashboard_backend.py
) else if "%choice%"=="3" (
    echo.
    echo Starting both Flask API and Streamlit Dashboard...
    echo.
    echo Flask API: http://localhost:5000
    echo Streamlit: http://localhost:8501
    echo.
    start /b python dashboard_backend.py
    timeout /t 3 /nobreak >nul
    streamlit run streamlit_dashboard.py
) else (
    echo Invalid choice!
    pause
    exit /b 1
)

pause
