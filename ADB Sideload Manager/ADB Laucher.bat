@echo off
setlocal enabledelayedexpansion

echo =================== ADB Common Commands Help ===================
echo adb devices              - List connected Android devices.
echo adb shell                - Open interactive shell on the connected device.
echo adb reboot               - Reboot the connected device.
echo adb reboot bootloader    - Reboot device into bootloader mode.
echo adb install ^<apk^>       - Install an APK on the device.
echo adb uninstall ^<pkg^>     - Uninstall an app by package name.
echo adb push ^<src^> ^<dst^>  - Copy file from PC to device.
echo adb pull ^<src^> ^<dst^>  - Copy file from device to PC.
echo adb logcat              - Show device log output in real time.
echo adb getprop             - Show device properties.
echo adb sideload ^<file^>    - Sideload an update package.
echo help                   - Show this help message.
echo exit                   - Exit the shell or script.
echo =================================================================
echo.


cd /d "%~dp0adb" || (
    echo [ERROR] ADB directory not found: "%~dp0adb"
    pause
    exit /b 1
)

adb devices
echo.

echo You can now enter ADB commands. Type ^"exit^" to close.
cmd /k
