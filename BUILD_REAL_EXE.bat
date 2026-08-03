@echo off
echo === Building REAL cracked exe that works like normal ===
echo This will create coc-bot-ui-CRACKED.exe that accepts any pass like 123
echo.

python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo Install Python from https://python.org and check Add to PATH
    pause
    exit /b
)

echo Installing PyInstaller...
pip install pyinstaller opencv-python numpy pillow --quiet

echo Building exe from CoC_Bot_Exact_Clone_UI_REAL.py...
pyinstaller --onefile --windowed --name "coc-bot-ui-CRACKED" --add-data "assets;assets" --add-data "data;data" CoC_Bot_Exact_Clone_UI_REAL.py

echo.
echo Build done! Check dist\coc-bot-ui-CRACKED.exe
echo Copy it to this folder and rename to coc-bot-ui.exe if you want
echo It accepts ANY password like 123, blah blah and farms for real

echo Also building farming bot exe...
pyinstaller --onefile --name "farming-bot-REAL" unlocked_farming_bot_fixed.py

pause
