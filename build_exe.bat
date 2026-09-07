@echo off
title Build Viddown Executable
cd /d "%~dp0"

echo =======================================================
echo   Building Viddown Standalone Windows Executable
echo =======================================================
echo.

REM Ensure FFmpeg and FFprobe binaries exist in bin/ folder before packaging
if not exist "bin\ffmpeg.exe" (
    echo [Info] Downloading static FFmpeg and FFprobe binaries...
    python -c "import os, shutil, static_ffmpeg; ffmpeg_exe, ffprobe_exe = static_ffmpeg.run.get_or_fetch_platform_executables_else_raise(); os.makedirs('bin', exist_ok=True); shutil.copy(ffmpeg_exe, 'bin/ffmpeg.exe'); shutil.copy(ffprobe_exe, 'bin/ffprobe.exe')"
)

python -m PyInstaller --noconsole --onefile --icon=icon.ico --name="Viddown" --add-data "bin;bin" --collect-all customtkinter --collect-all yt_dlp --collect-all imageio_ffmpeg --collect-all mutagen --collect-all PIL --collect-all darkdetect main.py

if %ERRORLEVEL% EQU 0 (
    echo.
    echo =======================================================
    echo   BUILD SUCCESSFUL!
    echo   Executable located at: dist\Viddown.exe
    echo =======================================================
) else (
    echo.
    echo Build failed. Check the error output above.
)
pause
