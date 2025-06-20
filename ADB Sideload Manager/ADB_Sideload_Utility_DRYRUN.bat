@echo off
setlocal EnableDelayedExpansion

REM === DRY RUN MODE ===
set DRYRUN=1

REM === Setup Paths ===
set BASEDIR=%~dp0
set FILEDIR=%BASEDIR%File
set LOGDIR=%BASEDIR%Logs
set ADBEXE=%BASEDIR%ADB\adb.exe

if not exist "%LOGDIR%" mkdir "%LOGDIR%"

REM === Start ADB Server ===
"%ADBEXE%" start-server >nul 2>&1

REM === USB Detection ===
:DeviceSelection
cls
echo ===========================================================================================
echo                     ADB Sideload Utility - X (DRY RUN MODE)
set i=0
for /f "skip=1 tokens=1,2" %%a in ('"%ADBEXE%" devices') do (
    if not "%%a"=="" (
        set /a i+=1
        set "device[!i!]=%%a"
        echo   !i!. %%a (%%b)
    )
)
if %i%==0 (
    echo.
    echo  No ADB devices found via USB.
    echo ===========================================================================================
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
for /f %%a in ('wmic os get localdatetime ^| find "."') do set datetime=%%a
set LOGDATE=!datetime:~0,4!-!datetime:~4,2!-!datetime:~6,2!
set LOGTIME=!datetime:~8,2!-!datetime:~10,2!-!datetime:~12,2!
set SESSION_LOG=%LOGDIR%\!LOGDATE!_!LOGTIME!_!ADB_SN!_DRYRUN.txt

REM === File Navigation ===
set "CURRENT_DIR=%FILEDIR%"

:MenuLoop
cls
echo ==================================================
echo    Device: !ADB_SN!        Directory: !CURRENT_DIR!
echo ==================================================
echo.
set i=0
REM === List folders ===
for /f "delims=" %%f in ('dir /b /ad "!CURRENT_DIR!"') do (
    set /a i+=1
    set "item[!i!]=!CURRENT_DIR!\%%f"
    echo   !i!. [DIR] %%f
)

REM === List ZIP files with size and fallback if none ===
set zipFound=0
for /f "delims=" %%f in ('2^>nul dir /b /a-d "!CURRENT_DIR!\*.zip"') do (
    set /a i+=1
    set "item[!i!]=!CURRENT_DIR!\%%f"
    for %%s in ("!CURRENT_DIR!\%%f") do set "fsize=%%~zs"
    set /a fMB=!fsize!/1024/1024
    echo   !i!.       %%f   (!fMB! MB)
    set zipFound=1
)
if !zipFound!==0 echo   [No .zip files found in this directory]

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

REM === Check .zip extension ===
set "ext=!selectedItem:~-4!"
if /i not "!ext!"==".zip" (
    echo [ERROR] Only .zip files are supported for sideload.
    pause
    goto MenuLoop
)

REM === Simulate sideload ===
echo.
echo --------------------------------------------------
echo Selected file: !selectedItem!
echo Please wait... Simulating sideload operation...
echo --------------------------------------------------
echo.
echo [DRYRUN] Simulated sideload on device !ADB_SN! using file !selectedItem! > "!SESSION_LOG!"
echo [INFO] Start Time: %date% %time% >> "!SESSION_LOG!"
echo [INFO] Command That Would Run: %ADBEXE% -s !ADB_SN! sideload "!selectedItem!" >> "!SESSION_LOG!"
echo [DRYRUN] No actual sideload performed. >> "!SESSION_LOG!"

REM === Display log to screen ===
echo.
echo ---------------- DRY RUN OUTPUT ----------------
type "!SESSION_LOG!"
echo --------------------------------------------------
echo [DRYRUN] Completed at %date% %time% >> "!SESSION_LOG!"
echo --------------------------------------------------
echo [SIMULATED] Press any key to return.
echo --------------------------------------------------
pause
goto MenuLoop