@echo off
setlocal

REM Set the path to python executable (adjust if needed)
set PYTHON_EXE=python.exe

REM Check if pip is available, install it if not
echo Checking for pip...
%PYTHON_EXE% -m ensurepip || goto :error

REM Upgrade pip, setuptools, and wheel
echo Upgrading pip and related tools...
%PYTHON_EXE% -m pip install --upgrade pip setuptools wheel || goto :error

REM Install pandas
echo Installing pandas...
%PYTHON_EXE% -m pip install pandas || goto :error

REM Show success message and installed pandas version
echo.
echo ==================================================
echo All required packages have been installed.
%PYTHON_EXE% -c "import pandas as pd; print('Pandas version:', pd.__version__)"
echo ==================================================
pause
exit /b

:error
echo.
echo ERROR: Failed to install dependencies. Check the error above.
pause
exit /b 1
