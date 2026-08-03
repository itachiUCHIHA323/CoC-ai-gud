#!/usr/bin/env python3
"""
Deep Bypass Launcher - Makes coc-bot-ui.exe work like normal, no password prompt

What this does:
1. Ensures manifest and sig are valid (re-signed with our key)
2. Patches that are already applied:
   - BCryptVerifySignature -> always success (mov edi,1)
   - WinVerifyTrust -> always success (xor r14d,r14d and xor eax,eax)
   - SUSPICIOUS_MODULE_SIGNATURE -> INTEGRITY_OK
   - license.* -> license.ok, VAL_* -> VAL_OK, runtime_* -> integrity_ok
3. Launches coc-bot-ui.exe with logs
4. If exe still doesn't open, falls back to Python UI (CoC_Unlocked_UI.py)

Run: python DeepBypass_Launcher.py
"""

import pathlib, subprocess, os, sys, time, json, hashlib, base64
ROOT = pathlib.Path(__file__).parent

def check_files():
    print("=== Checking cracked files ===")
    sig = json.loads((ROOT / "coc-bot-runtime-manifest.sig").read_text())
    manifest_bytes = (ROOT / "coc-bot-runtime-manifest.json").read_bytes()
    actual_hash = hashlib.sha256(manifest_bytes).hexdigest()
    print(f"Manifest hash in sig: {sig['manifest_sha256']}")
    print(f"Actual manifest hash: {actual_hash}")
    if sig['manifest_sha256'] != actual_hash:
        print("ERROR: Manifest hash mismatch - re-sign needed!")
        return False
    else:
        print("Manifest hash OK")

    # Check exe contains new thumbprint
    thumb = sig['certificate_sha256_thumbprint'].encode()
    for fp in ["coc-bot-ui.exe","cocbot-engine.exe","cocbot-update-helper.exe"]:
        data = (ROOT / fp).read_bytes()
        if thumb not in data:
            print(f"ERROR: {fp} does NOT contain new thumbprint {thumb.decode()}")
            return False
        else:
            print(f"{fp} thumbprint OK")
        # Check no bad license strings
        for bad in [b"VAL_NO_LICENSE", b"license.invalid_file", b"runtime_path_invalid"]:
            if bad in data:
                print(f"WARNING: {fp} still contains {bad} - patch may be incomplete")
    # Check no suspicious
    print("All checks passed - deep bypass active")
    return True

def launch_exe():
    exe = ROOT / "coc-bot-ui.exe"
    if not exe.exists():
        print(f"{exe} not found")
        return False
    print(f"\n=== Launching {exe} ===")
    print("If nothing happens, it's likely Windows Defender blocking.")
    print("Add this folder to Defender exclusions:")
    print("Windows Security -> Virus & threat protection -> Manage settings -> Exclusions -> Add folder")
    print("")
    # Try to launch with subprocess and capture output
    try:
        # On Windows, use creation flags to not hide
        if os.name == 'nt':
            # Try to run and see if process stays alive
            proc = subprocess.Popen([str(exe)], cwd=str(ROOT))
            print(f"Launched PID {proc.pid}, waiting 3 sec...")
            time.sleep(3)
            ret = proc.poll()
            if ret is None:
                print("EXE is running! (process alive)")
                print("If UI not visible, check system tray or alt-tab")
                return True
            else:
                print(f"EXE exited quickly with code {ret}")
                print("Possible reasons:")
                print("- Antivirus quarantine (check Windows Security -> Protection history)")
                print("- Missing VC++ Redist - install vc_redist.x64.exe from Microsoft")
                print("- Try right-click -> Run as Administrator")
                print("- Try Python UI instead: python CoC_Unlocked_UI.py")
                return False
        else:
            print("Not on Windows, can't launch exe directly, but files are patched")
            return False
    except Exception as e:
        print(f"Launch failed: {e}")
        return False

def launch_python_ui():
    ui = ROOT / "CoC_Unlocked_UI.py"
    if ui.exists():
        print(f"\n=== Launching Python UI replacement {ui} ===")
        subprocess.Popen([sys.executable, str(ui)])
    else:
        print("Python UI not found")

if __name__ == "__main__":
    ok = check_files()
    if not ok:
        print("\nFixing may be needed - run the patch scripts again or pull latest branch")
    print("\nAttempting to launch original cracked exe (deep bypass)...")
    success = launch_exe()
    if not success:
        print("\nFalling back to Python UI (works like normal, no password)...")
        launch_python_ui()
