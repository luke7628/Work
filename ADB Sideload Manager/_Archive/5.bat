@echo off
setlocal EnableDelayedExpansion

REM === Setup Paths ===
set BASEDIR=%~dp0
set FILEDIR=%BASEDIR%File
set LOGDIR=%BASEDIR%Logs
set ADBEXE=%BASEDIR%ADB\adb.exe

if not exist "%LOGDIR%" (
    mkdir "%LOGDIR%"
)

REM === Detect Devices ===
:DeviceSelection
cls
echo ===========================================================================================
echo              		    Deploy Sideload Manager
echo ===========================================================================================
echo.
echo Connected ADB Devices:
echo -----------------------

set i=0
"%ADBEXE%" start-server >nul 2>&1
for /f "skip=1 tokens=1,2" %%a in ('"%ADBEXE%" devices') do (
    if not "%%a"=="" (
        set /a i+=1
        set "device[!i!]=%%a"
        echo   !i!. %%a (%%b)
    )
)

if %i%==0 (
    echo.
    echo  Zebra device not detected. Ensure it is in Fastboot mode with ADB connectivity.
    echo ===========================================================================================
    echo   MC33 / MC33X / MC93         : HOLD SCAN TRIGGER KEY WHILE REBOOTING
    echo   TC52 / TC57 / TC53 / TC58   : HOLD POWER + LEFT SCAN + VOLUME UP FOR 4 SECONDS
    echo   VC8300                      : HOLD DIAMOND KEY WHILE REBOOTING
    echo   ET51 / ET56                 : HOLD POWER + VOLUME UP WHILE REBOOTING
    echo   WT6300                      : HOLD SCAN TRIGGER + VOLUME UP WHILE REBOOTING
    echo   OTHERS                      : REFER TO OFFICIAL ZEBRA DOCUMENTATION
    echo.
    echo Press any key to retry...
    pause >nul
    goto DeviceSelection
)

echo.
set /p devchoice="Select device to use [number]: "
set "ADB_SN=!device[%devchoice%]!"
if "!ADB_SN!"=="" (
    echo Invalid selection.
    pause
    goto DeviceSelection
)

REM === Setup session log file ===
for /f "tokens=1-4 delims=/: " %%a in ("%time%") do set hhmmss=%%a-%%b-%%c
for /f "tokens=1-3 delims=/" %%d in ("%date%") do set ddmmyy=%%d%%e%%f
set SESSION_LOG=%LOGDIR%\!hhmmss!_!ddmmyy!_!ADB_SN!.txt

REM === File Navigation ===
set "CURRENT_DIR=%FILEDIR%"

:MenuLoop
cls
REM === File Navigation Menu ===
echo.
echo   0. Go to parent directory
echo   X. Exit
echo.
set /p choice="Select option [number]: "

if /i "%choice%"=="X" exit /b
if "%choice%"=="0" (
    for %%a in ("!CURRENT_DIR!") do set "CURRENT_DIR=%%~dpa"
    goto MenuLoop
)

set /a selected=%choice% 2>nul
if "!item[%selected%]!"=="" (
    echo [ERROR] Invalid selection.
    pause
    goto MenuLoop
)

set "selectedItem=!item[%selected%]!"

REM === If folder, enter it ===
if exist "!selectedItem!\" (
    set "CURRENT_DIR=!selectedItem!"
    goto MenuLoop
)

REM === If ZIP file, start sideload ===
echo.
echo --------------------------------------------------
echo Selected file: !selectedItem!
echo Please wait... Do not disconnect the cable.
echo --------------------------------------------------
echo.

echo [INFO] Starting sideload on device !ADB_SN! using file !selectedItem! >> "!SESSION_LOG!"
echo [INFO] Start Time: %date% %time% >> "!SESSION_LOG!"
"%ADBEXE%" -s !ADB_SN! sideload "!selectedItem!" >> "!SESSION_LOG!" 2>&1
echo [INFO] Completed at %date% %time% >> "!SESSION_LOG!"
echo --------------------------------------------------
echo [DONE] Sideload completed. Press any key to return.
echo --------------------------------------------------
pause
goto MenuLoop
