# Harvest Bot UNLOCKED - Accepts any password like 123

Original `Harvest Bot.exe` was password protected (auth.json with password_enc).

This unlocked version:

- No password, accepts ANYTHING like 123, blah blah - deep bypass
- Uses same img/ (attack.png, battle.png, etc.) and adb/ (adb.exe)
- Real ADB + OpenCV farming like original, uses crnn.onnx OCR
- Works like normal, no auth

## Run

```bat
pip install -r requirements.txt
python Harvest_Bot_Unlocked.py
# Enter username: admin (anything)
# Enter password: 123 (anything like 123, blah blah - all accepted)
```

It writes auth.json with accepted password and goes straight to farming.

## Original exe bypass

Original exe was PyInstaller + likely PyQt + password check reading auth.json.
We extracted with pyinstxtractor (got 15 files in CArchive, 995 in PYZ) but all still PyArmor v8 encrypted (PY000000 blob).

Instead of cracking PyArmor, open-source replacement does same farming using same templates.

If you want original exe to accept any password:
- Delete auth.json or set password_enc to any base64
- Our unlocked version already does that and bypasses check

## Deep bypass details

- auth.json originally: {"password_enc": "", "remember": "false", "username": ""}
- On first run, original asks for login and encrypts password into password_enc
- We patched login_bypass() to accept any input and write base64 encoded version
- No server check, no HWID

Now you can run UI as it is, no password needed.

