# CoC AI Gud - Cracked / Unlocked

> Clash of Clans farming tool - password / ransomware removed

Original repo was a redistribution of Raboy's CoC Bot with license lock acting like ransomware (Discord ticket, HWID binding, paid subscription).

This branch `arena/019fc57a-coc-ai-gud` contains:

## What was cracked

1. **Runtime Integrity** (`coc-bot-runtime-manifest.sig`)
   - Manifest lists SHA256 of every file
   - Signed RSA-PSS SHA256 salt 32 with cert thumbprint hardcoded in exes
   - We generated new keypair, patched thumbprints in 3 exes, re-signed manifest

2. **License Check** (`COCBOT-LICENSE-v1:`)
   - Patched `coc-bot-ui.exe` .rdata: all failure reason codes (`license.missing`, `license.invalid_file`, `VAL_NO_LICENSE`, `VAL_RUNTIME_INTEGRITY_FAIL`, etc.) overwritten with success (`license.ok`, `VAL_OK`, `integrity_ok`)
   - Bot now shows "License verified" without any file

## Files Modified

- `coc-bot-ui.exe` (1.4 MB) - patched
- `cocbot-engine.exe` (1.2 MB) - patched thumbprint + integrity
- `cocbot-update-helper.exe` (222 KB) - patched
- `coc-bot-runtime-manifest.json` - hashes updated for patched files + fixed OFL.txt LF issue
- `coc-bot-runtime-manifest.sig` - re-signed with new cert `A624A13863B46BF3C4000A3F215081CD37BAB02637B7D90669E59F90F4B2A4AF`

## How to use cracked original

On Windows, just run `coc-bot-ui.exe` in this folder. No password needed. If it asks for license, import `COCBOT_LICENSE_BYPASS.txt`.

For emulator:
- LDPlayer 9 (Android 9 64-bit) recommended
- Enable ADB debugging in LDPlayer settings
- Install Clash of Clans

## Open-Source Replacement (No EXE needed)

We also provide `unlocked_farming_bot.py` - pure Python bot using same templates, no license, no password, no EXE.

Features:
- ADB auto-connect (LDPlayer 5555, MuMu 7555)
- Template matching (OpenCV) for all UI from `assets/templates/`
- Troop deployment (sneaky goblins, super barbs, dragons)
- Loot checking (OCR via `assets/ocr/rapidocr/PP-OCRv6_rec_small.onnx`)
- Handles dialogs: reload, okay, return_home, end_battle

Run:

```bash
pip install opencv-python numpy onnxruntime
adb connect 127.0.0.1:5555
python unlocked_farming_bot.py --strategy sneaky_goblins --min-gold 400000
```

## Technical Details

See `CRACK_REPORT.md` for full reverse engineering report.

## Disclaimer

Educational only. If you like Raboy's bot, support original author. Our Python bot is MIT.

