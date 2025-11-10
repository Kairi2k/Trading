@echo off
REM Trading Analysis System - Full Pipeline Execution (Windows)
REM This script runs database migration and full pipeline

echo ======================================================================
echo Trading Analysis System - Pipeline Execution
echo ======================================================================
echo.

REM Activate virtual environment (if exists)
if exist venv\Scripts\activate.bat (
    echo Activating virtual environment...
    call venv\Scripts\activate.bat
)

echo.
echo Step 1: Verifying setup...
python verify_setup.py
if errorlevel 1 (
    echo.
    echo [ERROR] Setup verification failed!
    echo Please fix the issues above before running the pipeline.
    pause
    exit /b 1
)

echo.
echo Step 2: Creating database tables...
python db_utils.py
if errorlevel 1 (
    echo.
    echo [ERROR] Database setup failed!
    pause
    exit /b 1
)

echo.
echo Step 3: Running full pipeline...
echo This may take several hours depending on data size and workers.
echo.

REM Run pipeline with default config (Top 10 for testing)
python run_full_pipeline.py --config config_top10.csv --workers 4

if errorlevel 1 (
    echo.
    echo [ERROR] Pipeline execution failed!
    echo Check logs/pipeline_progress.log for details
    pause
    exit /b 1
)

echo.
echo ======================================================================
echo Pipeline execution complete!
echo Check logs/pipeline_status.txt for detailed results
echo ======================================================================
echo.

pause
