@echo off
cd /d "%~dp0\Install\File"

REM Check if cookies.pkl exists in current directory
if exist cookies.pkl (
    echo [INFO] Cookie found, skipping login.
) else (
    echo [INFO] Cookie not found, starting login and cookie export...
    ..\python.exe export_cookie.py
)

REM Run the main batch check script
echo ================================
echo Starting batch Honeywell check...
echo ================================
..\python.exe Honeywell_SN_Batch_Check.py

pause
