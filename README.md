# Patched Harvest - UNLOCKED

Original Harvest Bot.exe was password protected (auth.json with password_enc).

This is **Patched Harvest** - accepts any password like 123, blah blah.

## What's inside (only requirements to run UI as it is)

- `Harvest_Bot_Unlocked.py` - No password, accepts ANYTHING like 123
- `Clash2_Unlocked_Farmer.py` - Bonus Clash2 unlocked
- `CoC_Bot_Exact_Clone_UI_REAL.py` - Exact clone UI that accepts 123
- `Clash2_images/` - 807 templates from old bot (if you want)
- `config.db` - Original config
- `requirements.txt`

## Run

```bash
pip install -r requirements.txt
python Harvest_Bot_Unlocked.py
# Enter username: anything
# Enter password: 123 (anything like 123, blah blah - all accepted)
```

Deep bypass: `login_bypass()` always returns True, writes auth.json with base64 of whatever you typed.

No PyArmor, no license, works like normal.

## Build exe like original

```bat
BUILD_REAL_EXE.bat
pyinstaller --onefile --windowed --name "Harvest-Bot-CRACKED" Harvest_Bot_Unlocked.py
```

Now accepts any pass and runs UI as it is.
