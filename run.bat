@echo off
title YT-DLP Universal Media Downloader
cd /d "%~dp0"

echo =======================================================
echo   Launching YT-DLP Universal Media Downloader...
echo =======================================================

python main.py
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo An error occurred while running the app.
    echo Make sure dependencies are installed: pip install -r requirements.txt
    pause
)
