@echo off
REM Change directory to the folder where this script is located
cd /d "%~dp0"
REM Set INSTALLDIR to parent directory (where python.exe is expected)
set INSTALLDIR=..

REM Check if python.exe exists in the parent directory
if exist "%INSTALLDIR%\python.exe" (
    set PYTHON=%INSTALLDIR%\python.exe
) else (
    echo [ERROR] python.exe not found in parent Install directory.
    pause
    exit /b 1
)

REM Install all required Python packages
%PYTHON% -m pip install pandas openpyxl xlrd requests tqdm colorama urllib3 selenium

pause
