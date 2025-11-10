@echo off
REM Trading Analysis System - Database Synchronization (Windows)

echo ======================================================================
echo Trading Analysis System - Database Sync
echo ======================================================================
echo.

REM Activate virtual environment (if exists)
if exist venv\Scripts\activate.bat (
    echo Activating virtual environment...
    call venv\Scripts\activate.bat
)

echo.
echo Select sync operation:
echo 1) Full sync (Remote to Local)
echo 2) Full sync (Local to Remote)
echo 3) Incremental sync (Last 24h, Remote to Local)
echo 4) Check sync status
echo.

set /p choice="Enter choice (1-4): "

if "%choice%"=="1" (
    echo.
    echo Starting full sync from Remote to Local...
    python sync_local_db.py --full
) else if "%choice%"=="2" (
    echo.
    echo Starting full sync from Local to Remote...
    python sync_local_db.py --full --direction local_to_remote
) else if "%choice%"=="3" (
    echo.
    echo Starting incremental sync (last 24 hours)...
    python sync_local_db.py --incremental
) else if "%choice%"=="4" (
    echo.
    echo Checking synchronization status...
    python sync_local_db.py --status
) else (
    echo Invalid choice!
    pause
    exit /b 1
)

echo.
echo ======================================================================
echo Sync operation complete!
echo ======================================================================
echo.

pause
