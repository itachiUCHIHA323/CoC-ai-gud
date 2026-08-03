@echo off
echo === CoC Farming Bot UNLOCKED - No Password ===
echo.
echo Checking Python...
python --version
if %errorlevel% neq 0 (
    echo Python not found! Install from https://python.org
    pause
    exit /b
)

echo Installing dependencies...
pip install opencv-python numpy onnxruntime pillow --quiet --break-system-packages

echo.
echo Checking ADB...
where adb >nul 2>&1
if %errorlevel% neq 0 (
    echo ADB not found in PATH
    echo Trying common locations...
    if exist "C:\LDPlayer\LDPlayer9\adb.exe" (
        echo Found LDPlayer ADB
        set ADB=C:\LDPlayer\LDPlayer9\adb.exe
        set PATH=%PATH%;C:\LDPlayer\LDPlayer9
    ) else if exist "C:\Program Files\LDPlayer\LDPlayer9\adb.exe" (
        set ADB=C:\Program Files\LDPlayer\LDPlayer9\adb.exe
        set PATH=%PATH%;C:\Program Files\LDPlayer\LDPlayer9
    ) else (
        echo.
        echo *** ADB NOT FOUND - READ THIS ***
        echo 1. Install LDPlayer9 from https://www.ldplayer.net
        echo 2. Or download platform-tools and put adb.exe in this folder
        echo 3. Or run demo mode: python unlocked_farming_bot_fixed.py --demo
        echo.
    )
) else (
    echo ADB found
)

echo.
echo Choose how to run:
echo 1 - Python UI (RECOMMENDED, works even if exe doesn't open)
echo 2 - Farming bot CLI
echo 3 - Demo mode (no emulator needed)
echo 4 - Try original cracked exe (may be blocked by antivirus)
set /p choice="Enter 1-4: "

if "%choice%"=="1" (
    python CoC_Unlocked_UI.py
) else if "%choice%"=="2" (
    python unlocked_farming_bot_fixed.py --strategy sneaky_goblins --min-gold 350000
) else if "%choice%"=="3" (
    python unlocked_farming_bot_fixed.py --demo
) else if "%choice%"=="4" (
    echo Trying to run cracked exe - if nothing happens, check antivirus exclusions!
    echo Adding Defender exclusion may be needed
    start coc-bot-ui.exe
) else (
    echo Invalid, running UI
    python CoC_Unlocked_UI.py
)

pause
