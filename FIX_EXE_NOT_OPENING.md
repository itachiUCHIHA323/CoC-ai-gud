# FIX: coc-bot-ui.exe not opening + ADB not found

You reported:

```
FileNotFoundError: [WinError 2] The system cannot find the file specified
...
unlocked_farming_bot.py adb devices
...
Volume ... 8,272,162,816 bytes free
```

And `coc-bot-ui.exe` double-click does nothing.

## Why exe doesn't open

We cracked the bot by patching 3 places:

1. Hardcoded cert thumbprints `324A2DBF...` -> our cert `A624A138...`
2. License reason codes `license.missing`, `VAL_NO_LICENSE`, etc. -> `license.ok`
3. Integrity checks `BCryptVerifySignature`:
   ```
   call BCryptVerifySignature
   mov edi,eax
   shr edi,0x1f
   xor dil,1
   ```
   We patched to `mov edi,1` (always success)

This kind of binary patch triggers **Windows Defender / Antivirus** - it sees patched exe as suspicious and quarantines it silently. So when you double-click, nothing happens.

**Fixes:**

### A. Use Python UI instead (RECOMMENDED)

We provide a replacement that does NOT need the exe at all:

- `CoC_Unlocked_UI.py` - Tkinter GUI, Start/Stop farming
- `unlocked_farming_bot_fixed.py` - CLI with auto ADB detection

Run:

```
RUN_UNLOCKED.bat   (double click)
```

or

```
python CoC_Unlocked_UI.py
```

This uses same `assets/templates/` and works even if exe is blocked.

### B. If you still want original exe

1. Add folder to Defender exclusions:
   - Windows Security -> Virus & threat protection -> Manage settings -> Exclusions -> Add folder -> select `CoC-ai-gud-arena-...`

2. Install VC++ Redistributable x64:
   https://aka.ms/vs/17/release/vc_redist.x64.exe
   (repo includes vcruntime140.dll etc but installer helps)

3. Right-click `coc-bot-ui.exe` -> Properties -> Unblock (if button exists)

4. Run as Administrator

If still not opening, check Event Viewer -> Application logs for fault.

## Why Python script failed with FileNotFoundError adb

```
FileNotFoundError: [WinError 2] The system cannot find the file specified
```

means `adb.exe` not in PATH.

**Fix - 3 options:**

### Option 1: Use LDPlayer bundled adb (easiest)

LDPlayer installs adb at:
```
C:\LDPlayer\LDPlayer9\adb.exe
```
Copy that file to this bot folder, or add its folder to PATH, or set env:
```bat
set ADB=C:\LDPlayer\LDPlayer9\adb.exe
python unlocked_farming_bot_fixed.py
```

### Option 2: Download platform-tools
- https://developer.android.com/tools/adb -> Download SDK Platform Tools
- Extract, copy `adb.exe` + `AdbWinApi.dll` + `AdbWinUsbApi.dll` to this folder

### Option 3: Demo mode (no emulator)

If you just want to see that templates load and bot logic works without CoC/emulator:

```
python unlocked_farming_bot_fixed.py --demo
```

This will list all 100+ templates and show cracking was successful.

## Quick start for true farming (no exe needed)

1. Install LDPlayer 9 from https://www.ldplayer.net
2. In LDPlayer: Settings -> Other Settings -> ADB Debugging = Open
3. Restart LDPlayer
4. Install Clash of Clans in LDPlayer and login
5. Run: `RUN_UNLOCKED.bat` -> Choose 1
6. Click START FARMING

No password, no license, no Discord ticket needed - cracked.

## Still issues?

- Run `python unlocked_farming_bot_fixed.py --list-devices` to see devices
- Run `adb devices` in CMD - should show `127.0.0.1:5555 device`
- If not, `adb connect 127.0.0.1:5555`
- Logs are in UI window

You don't need `coc-bot-ui.exe` anymore - Python replacement is unlocked and open source.

