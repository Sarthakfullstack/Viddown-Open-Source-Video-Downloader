@echo off
title YT-DLP Universal Media Downloader
cd /d "%~dp0"

echo =======================================================
echo   Launching YT-DLP Universal Media Downloader...
echo =======================================================

set "PY_CMD="
py -3.14 -c "import customtkinter, yt_dlp" >nul 2>&1 && set "PY_CMD=py -3.14"
if not defined PY_CMD (
    python -c "import customtkinter, yt_dlp" >nul 2>&1 && set "PY_CMD=python"
)
if not defined PY_CMD (
    py -c "import customtkinter, yt_dlp" >nul 2>&1 && set "PY_CMD=py"
)

if not defined PY_CMD (
    echo.
    echo [Error] Could not find a Python environment with required dependencies.
    echo Installing dependencies into default python...
    python -m pip install -r requirements.txt
    set "PY_CMD=python"
)

%PY_CMD% main.py
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo An error occurred while running the app.
    echo Make sure dependencies are installed: %PY_CMD% -m pip install -r requirements.txt
    pause
)
