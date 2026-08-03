#!/usr/bin/env python3
"""
CoC Farming Bot - Unlocked UI (replaces coc-bot-ui.exe which may not open)

Why original exe doesn't open?
- We patched its integrity checks (BCryptVerifySignature forced to success) and license strings.
  Some antivirus quarantine the patched file -> "nothing happens".
- Flutter needs vcruntime140.dll, msvcp140.dll etc (included but may need VC++ Redist installed)
- Windows Defender SmartScreen blocks unsigned cracked exe.

This Python UI replaces it: No license, no password, works on any Windows.

Features:
- Start/Stop farming
- Strategy selector
- Loot thresholds
- Log window
- ADB device selector
- Demo mode (no emulator needed)

Run: python CoC_Unlocked_UI.py
Or double-click RUN_UNLOCKED.bat
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import threading, sys, pathlib, subprocess, os
ROOT = pathlib.Path(__file__).parent
sys.path.insert(0, str(ROOT))

# Try to import our fixed bot
try:
    import unlocked_farming_bot_fixed as bot_module
except:
    try:
        import unlocked_farming_bot as bot_module
    except Exception as e:
        bot_module = None
        print(f"Could not import bot module: {e}")

class BotUI:
    def __init__(self, root):
        self.root = root
        root.title("CoC Farming Bot - UNLOCKED (No Password)")
        root.geometry("750x550")
        
        # Title
        tk.Label(root, text="Clash of Clans - Farming Bot UNLOCKED", font=("Arial", 14, "bold")).pack(pady=10)
        tk.Label(root, text="Password / Ransomware Removed - Crack by Arena", fg="green").pack()

        # Controls frame
        frm = ttk.Frame(root)
        frm.pack(pady=10, fill="x", padx=10)

        ttk.Label(frm, text="Device:").grid(row=0, column=0, sticky="w")
        self.device_var = tk.StringVar(value="auto")
        ttk.Entry(frm, textvariable=self.device_var, width=30).grid(row=0, column=1, sticky="w", padx=5)
        ttk.Button(frm, text="Detect ADB", command=self.detect_adb).grid(row=0, column=2, padx=5)

        ttk.Label(frm, text="Strategy:").grid(row=1, column=0, sticky="w", pady=5)
        self.strategy_var = tk.StringVar(value="sneaky_goblins")
        ttk.Combobox(frm, textvariable=self.strategy_var, values=["sneaky_goblins","super_barbs","mass_dragons"], width=27).grid(row=1, column=1, sticky="w", padx=5)

        ttk.Label(frm, text="Min Gold:").grid(row=2, column=0, sticky="w")
        self.gold_var = tk.StringVar(value="350000")
        ttk.Entry(frm, textvariable=self.gold_var, width=30).grid(row=2, column=1, sticky="w", padx=5)

        ttk.Label(frm, text="Min Elixir:").grid(row=2, column=2, sticky="w")
        self.elixir_var = tk.StringVar(value="350000")
        ttk.Entry(frm, textvariable=self.elixir_var, width=15).grid(row=2, column=3, sticky="w")

        # Buttons
        btn_frm = ttk.Frame(root)
        btn_frm.pack(pady=5)
        self.start_btn = ttk.Button(btn_frm, text="START FARMING", command=self.start_bot)
        self.start_btn.pack(side="left", padx=10)
        self.stop_btn = ttk.Button(btn_frm, text="STOP", command=self.stop_bot, state="disabled")
        self.stop_btn.pack(side="left", padx=10)
        ttk.Button(btn_frm, text="DEMO (no emulator)", command=self.run_demo).pack(side="left", padx=10)
        ttk.Button(btn_frm, text="FIX EXE NOT OPENING", command=self.show_fix).pack(side="left", padx=10)

        # Log
        self.log_text = scrolledtext.ScrolledText(root, height=20, width=90, font=("Consolas", 9))
        self.log_text.pack(pady=10, padx=10, fill="both", expand=True)
        self.log("Welcome to Unlocked CoC Bot\n")
        self.log("Original coc-bot-ui.exe was patched to remove license, but may be blocked by antivirus.\n")
        self.log("This Python UI replaces it and works without any password.\n")
        self.log(f"ADB found: {bot_module.ADB if bot_module else 'unknown'}")
        if bot_module:
            try:
                devs = bot_module.adb_devices()
                self.log(f"ADB devices: {devs if devs else 'None - start LDPlayer/MuMu'}\n")
            except Exception as e:
                self.log(f"ADB check error: {e}\n")

        self.bot_thread = None
        self.bot = None

    def log(self, msg):
        self.log_text.insert(tk.END, msg + "\n")
        self.log_text.see(tk.END)
        self.root.update_idletasks()

    def detect_adb(self):
        if not bot_module:
            self.log("Bot module not loaded")
            return
        adb_path = bot_module.find_adb()
        self.log(f"ADB path: {adb_path}")
        exists = pathlib.Path(adb_path).exists() if adb_path != "adb" else bool(__import__("shutil").which("adb"))
        self.log(f"ADB exists: {exists}")
        if not exists:
            self.log("ADB NOT FOUND - see fix below")
            self.show_fix()
        else:
            devs = bot_module.adb_devices()
            self.log(f"Devices: {devs}")

    def show_fix(self):
        msg = """
WHY ORIGINAL EXE (coc-bot-ui.exe) DOESN'T OPEN:

1. Antivirus (Windows Defender) quarantines cracked exe because we patched
   BCryptVerifySignature to always return success (mov edi,1).
   -> Add folder to Defender exclusions:
      Windows Security -> Virus & threat protection -> Manage settings -> Exclusions -> Add folder

2. Missing VC++ Redistributable:
   -> Install from: https://aka.ms/vs/17/release/vc_redist.x64.exe
   The repo includes concrt140.dll, vcruntime140.dll etc but system version may be needed.

3. Flutter Windows dependency:
   -> Need Windows 10 1903+ (you have 18363, should work but try update)

4. SmartScreen blocks unsigned:
   -> Right-click exe -> Properties -> Unblock

SOLUTION: Use THIS Python UI instead - it does NOT need coc-bot-ui.exe at all!
It uses same assets/templates and does farming directly via ADB.

For ADB error FileNotFoundError:
 - Install LDPlayer 9 from ldplayer.net - it includes adb.exe
 - Or copy adb.exe from C:\\LDPlayer\\LDPlayer9\\adb.exe to this folder
 - Or install platform-tools: https://developer.android.com/tools/adb

Then connect:
 adb connect 127.0.0.1:5555
"""
        messagebox.showinfo("Fix EXE not opening", msg)
        self.log(msg)

    def run_demo(self):
        self.log("Running DEMO mode (no device needed)...")
        if bot_module:
            threading.Thread(target=bot_module.demo_mode, daemon=True).start()
        else:
            self.log("Demo: Loaded templates:")
            import pathlib
            root = pathlib.Path(__file__).parent / "assets" / "templates"
            if root.exists():
                count = len(list(root.rglob("*.png")))
                self.log(f"Found {count} templates in assets/templates")

    def start_bot(self):
        if not bot_module:
            messagebox.showerror("Error", "Bot module not found - reinstall repo")
            return
        try:
            gold = int(self.gold_var.get())
            elixir = int(self.elixir_var.get())
        except:
            gold=350000
            elixir=350000
        device_id = self.device_var.get()
        if device_id == "auto" or not device_id:
            device_id = None
        strategy = self.strategy_var.get()

        self.log(f"Starting bot device={device_id} strategy={strategy} gold>={gold} elixir>={elixir}")
        self.start_btn.config(state="disabled")
        self.stop_btn.config(state="normal")

        def run():
            try:
                dev = bot_module.ensure_device(device_id)
                self.log(f"Using device {dev}")
                bot = bot_module.FarmingBot(dev, strategy=strategy, min_gold=gold, min_elixir=elixir)
                self.bot = bot
                bot.run_forever()
            except Exception as e:
                self.log(f"Bot stopped: {e}")
                self.root.after(0, lambda: self.stop_btn.config(state="disabled"))
                self.root.after(0, lambda: self.start_btn.config(state="normal"))

        self.bot_thread = threading.Thread(target=run, daemon=True)
        self.bot_thread.start()

    def stop_bot(self):
        self.log("Stopping bot...")
        if self.bot:
            self.bot.running = False
        self.start_btn.config(state="normal")
        self.stop_btn.config(state="disabled")

if __name__ == "__main__":
    root = tk.Tk()
    app = BotUI(root)
    root.mainloop()
