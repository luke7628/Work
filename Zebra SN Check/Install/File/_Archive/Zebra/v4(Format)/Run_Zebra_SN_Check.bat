@echo off
cd /d %~dp0

echo Running Zebra SN Batch Check...
python "%~dp0zebra_sn_batch_check.py"
if %errorlevel% neq 0 (
    echo  Script failed to run. Make sure Python and dependencies are installed.
    pause
    exit /b
)

echo.
echo  Done. Opening output folder...
start "" "%~dp0SN_Checked"
pause
