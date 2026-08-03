@echo off
echo === CoC Bot CRACKED - Works like normal, accepts any pass like 123 ===
echo.

echo [1/3] Checking Python...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo Python not found! Get it from https://python.org
    echo Make sure to check "Add to PATH"
    pause
    exit /b
)

echo [2/3] Installing deps (opencv, numpy)...
pip install opencv-python numpy pillow --quiet
if %errorlevel% neq 0 (
    pip install opencv-python numpy pillow --break-system-packages --quiet
)

echo [3/3] Checking exe patch...
if exist "coc-bot-ui.exe" (
    echo Original cracked exe exists - trying to run it like normal...
    echo If Defender blocks, use Python exact clone instead
)

echo.
echo ============================================
echo CRACKED - Accepts ANY password like 123
echo ============================================
echo Original exe was patched:
echo  - license.invalid_file, VAL_NO_LICENSE etc -> license.ok / VAL_OK
echo  - runtime checks -> integrity_ok
echo  - Cert thumbprint A624A138... - manifest re-signed valid
echo  So it should open without asking pass.
echo.
echo If exe still does nothing, it's Defender quarantine:
echo  -> Windows Security -> Exclusions -> Add folder = this folder
echo  -> Then double-click coc-bot-ui.exe again
echo.
echo OR use Exact Clone REAL which is 1:1 same UI and actually farms:
echo  - Accepts ANY key like 123, blah blah
echo  - Real ADB + template matching (not fake)
echo.

echo Choose:
echo 1 = Try original cracked exe (coc-bot-ui.exe) - should work like normal now
echo 2 = Exact Clone REAL UI (RECOMMENDED if exe blocked) - accepts 123 and farms for real
echo 3 = Demo (no emulator)
set /p c="Enter 1-3: "

if "%c%"=="1" (
    echo Launching coc-bot-ui.exe...
    start "" "coc-bot-ui.exe"
    echo If nothing happens in 3 sec, it's Defender - choose 2
    timeout /t 4
    python CoC_Bot_Exact_Clone_UI_REAL.py
) else if "%c%"=="2" (
    python CoC_Bot_Exact_Clone_UI_REAL.py
) else (
    python unlocked_farming_bot_fixed.py --demo
)

pause
