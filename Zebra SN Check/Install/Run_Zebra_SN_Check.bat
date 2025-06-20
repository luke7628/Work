@echo off
cd /d "%~dp0"
echo Running Zebra SN Batch Check...

:: Use the embedded Python interpreter
"Install\python.exe" "Install\File\zebra_sn_batch_check.py"

:: Open output folder if it exists
if exist "%~dp0SN_Checked" (
    echo.
    echo Opening output folder...
    start "" "%~dp0SN_Checked"
) else (
    echo.
    echo Output folder not found: %~dp0SN_Checked
)

pause
