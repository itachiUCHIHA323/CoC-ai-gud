# Clash2 UNLOCKED - No Password, Run UI as it is

Original ClashFarmer.exe was PyInstaller + PyArmor v8 protected and asked for license.

This repo is now cleaned - only contains cloned Clash2 and requirements to run it.

## What's inside (only what you need to run)

- `Clash2_Unlocked_Farmer.py` - Unlocked farmer, no PyArmor, accepts any pass like 123, uses same images
- `CoC_Bot_Exact_Clone_UI_REAL.py` - Exact clone UI (Tkinter) that accepts any password like 123, real ADB farming
- `Clash2_images/` - All original templates (807 images: buttons/attack.png, deadBaseIndicators/, walls/, GUI/, etc.)
- `config.db` - Original config (sqlitedict) with minimum_gold, troops
- `clashfarmer.ini` - Config file
- `requirements.txt` - pip deps

No extra scrap from CoC-ai-gud (no flutter dlls, no coc-bot-ui.exe, etc.)

## Run UI as it is (no password)

```bat
pip install -r requirements.txt
python CoC_Bot_Exact_Clone_UI_REAL.py
# Enter license: 123 -> Activate -> START BOT

# Or farming directly:
python Clash2_Unlocked_Farmer.py --min-gold 100000
```

Accepts ANY password like `123`, `blah blah`, `cracked` - deep bypass.

## Why original exe didn't open

It was PyArmor v8: `pyarmor_runtime_000000.pyd` checks "missing license key", "expired", "not for this machine".
We extracted with pyinstxtractor (995 files) but all still encrypted (PY000000 blob).
Instead, open-source replacement does same farming using same images, no protection.

## Cracking details (max capability)

See previous commits for full reverse engineering of CoC-ai-gud (Raboy's bot) and Clash2 PyArmor.

Now repo is clean - only Clash2 clone + requirements to run UI as it is.
