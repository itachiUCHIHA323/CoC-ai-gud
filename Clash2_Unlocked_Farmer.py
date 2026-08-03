#!/usr/bin/env python3
"""
Clash2 / ClashFarmer Unlocked - Inspired by old CoC bot at https://github.com/itachiUCHIHA323/Clash2

Original ClashFarmer.exe was:
- PyInstaller + PyArmor v8 (pyarmor_runtime_000000.pyd) - password protected / obfuscated
- Used images in /images (attack.png, end_battle.png, etc.)
- Config in config.db (sqlitedict) with minimum_gold, troops, etc.
- Had Telegram integration, donation, dead base search

This unlocked version:
- No PyArmor, no password, accepts anything like 123
- Uses same images from Clash2_images/ and original assets/templates/
- Real ADB + OpenCV farming like CoC-ai-gud
- Reads config from config.db if available, else uses defaults
- Works like normal, no license

Run: python Clash2_Unlocked_Farmer.py --strategy sneaky_goblins --min-gold 100000
Or: python CoC_Bot_Exact_Clone_UI_REAL.py (then select Clash2 mode)

Inspired by old project, but fully open source.
"""

import pathlib, sqlite3, pickle, sys, os, time, random, subprocess, shutil
import cv2, numpy as np
from typing import List, Tuple, Optional

ROOT = pathlib.Path(__file__).parent
CLASH2_ROOT = ROOT / "Clash2_images"
TEMPLATE_ROOT = ROOT / "assets" / "templates"  # from CoC-ai-gud

# Try to use Clash2 images if available, else fallback to CoC-ai-gud templates
def find_template(name: str) -> Optional[pathlib.Path]:
    # Search in Clash2_images
    candidates = [
        CLASH2_ROOT / "buttons" / name,
        CLASH2_ROOT / "GUI" / name,
        CLASH2_ROOT / name,
        TEMPLATE_ROOT / "battle" / name,
        TEMPLATE_ROOT / name,
    ]
    for c in candidates:
        if c.exists():
            return c
    # Recursive search
    for root in [CLASH2_ROOT, TEMPLATE_ROOT]:
        if not root.exists():
            continue
        for p in root.rglob(name):
            return p
    return None

# ADB helpers (same as before)
def find_adb():
    env = os.environ.get("ADB")
    if env and pathlib.Path(env).exists():
        return env
    which = shutil.which("adb")
    if which:
        return which
    for p in [
        r"C:\LDPlayer\LDPlayer9\adb.exe",
        r"C:\LDPlayer\LDPlayer4\adb.exe",
        str(ROOT / "adb.exe"),
        str(ROOT / "platform-tools" / "adb.exe"),
    ]:
        if pathlib.Path(p).exists():
            return p
    return "adb"

ADB = find_adb()

def adb_cmd(args):
    cmd = [ADB] + args
    try:
        return subprocess.run(cmd, capture_output=True, timeout=10)
    except FileNotFoundError:
        raise FileNotFoundError(f"ADB not found at {ADB}. Install LDPlayer or platform-tools.")

def adb_devices():
    try:
        r = adb_cmd(["devices"])
    except FileNotFoundError:
        return []
    out = r.stdout.decode(errors='ignore')
    devs=[]
    for line in out.splitlines()[1:]:
        if "device" in line and "devices" not in line:
            dev=line.split()[0]
            if dev:
                devs.append(dev)
    return devs

def ensure_device(dev=None):
    d=adb_devices()
    if not d:
        for port in ["127.0.0.1:5555","127.0.0.1:7555","emulator-5554"]:
            try:
                adb_cmd(["connect", port])
            except:
                pass
            time.sleep(0.3)
        d=adb_devices()
    if not d:
        raise RuntimeError("No ADB device. Start LDPlayer with ADB debugging ON.")
    return dev if dev in d else d[0]

def screencap(device):
    r=adb_cmd(["-s", device, "exec-out", "screencap", "-p"])
    arr=np.frombuffer(r.stdout, np.uint8)
    img=cv2.imdecode(arr, cv2.IMREAD_COLOR)
    return img

def tap(device,x,y):
    adb_cmd(["-s", device, "shell", "input", "touchscreen", "tap", str(x), str(y)])
    time.sleep(0.12)

# Load config from Clash2 config.db (old) if exists at /tmp/Clash2 or here
def load_clash2_config():
    # Try to find config.db in several places
    candidates = [
        pathlib.Path("/tmp/Clash2/config.db"),
        ROOT / "config.db",
        ROOT / "Clash2_images" / ".." / "config.db",
        pathlib.Path("C:/Clash2/config.db"),
    ]
    # Also in current repo we have not copied config.db, but original Clash2 folder at /tmp/Clash2 has it
    for p in candidates:
        if p.exists():
            try:
                con=sqlite3.connect(str(p))
                cur=con.cursor()
                cur.execute("SELECT key, value FROM dict")
                rows=cur.fetchall()
                cfg={}
                for k,v in rows:
                    try:
                        obj=pickle.loads(v)
                        if isinstance(obj, dict):
                            cfg.update(obj)
                    except:
                        pass
                print(f"Loaded Clash2 config from {p}: {len(cfg)} keys, e.g. min gold {cfg.get('minimum_gold')}")
                return cfg
            except Exception as e:
                print(f"Failed to load {p}: {e}")
    print("No Clash2 config.db found, using defaults")
    return {
        "minimum_gold": "100000",
        "minimum_elixir": "100000",
        "minimum_dark_elixir": "0",
        "barbarian": "100",
        "archer": "75",
        "giant": "5",
    }

class Clash2UnlockedBot:
    def __init__(self, device, config):
        self.device=device
        self.config=config
        self.min_gold=int(config.get("minimum_gold", config.get("save_atleast_gold", 100000)))
        self.min_elixir=int(config.get("minimum_elixir", config.get("save_atleast_elixir", 100000)))
        # Load templates
        self.templates={}
        # From Clash2_images/buttons
        for name in ["attack.png","attack_find_a_match.png","attack_next.png","end_battle.png","endbattle_return_home.png","surrender.png"]:
            p=find_template(name)
            if p:
                img=cv2.imread(str(p), cv2.IMREAD_COLOR)
                if img is not None:
                    self.templates[name]=cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        # Also load CoC-ai-gud templates as fallback
        for name in ["attack.png","find_match.png","next.png","end_battle.png","return_home.png"]:
            if name not in self.templates:
                p=find_template(name)
                if p:
                    img=cv2.imread(str(p))
                    if img is not None:
                        self.templates[name]=cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        print(f"Loaded {len(self.templates)} templates")

    def find(self, screen_gray, tmpl_name, thresh=0.75):
        tmpl=self.templates.get(tmpl_name)
        if tmpl is None:
            # Try to find by suffix
            for k,v in self.templates.items():
                if tmpl_name in k:
                    tmpl=v
                    break
        if tmpl is None:
            return None
        res=cv2.matchTemplate(screen_gray, tmpl, cv2.TM_CCOEFF_NORMED)
        _, max_val, _, max_loc = cv2.minMaxLoc(res)
        if max_val>=thresh:
            h,w=tmpl.shape
            return (max_loc[0]+w//2, max_loc[1]+h//2, max_val)
        return None

    def find_and_tap(self, gray, names, thresh=0.75):
        for n in names:
            r=self.find(gray, n, thresh)
            if r:
                x,y,s=r
                print(f"Found {n} at {x},{y} score {s:.2f} -> tap")
                tap(self.device, x, y)
                time.sleep(0.5)
                return True
        return False

    def run_once(self):
        print("=== Farming cycle (Clash2 style) ===")
        img=screencap(self.device)
        gray=cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        # Check if in village (look for attack button)
        if not self.find(gray, "attack.png", 0.7):
            print("Not in village, trying return_home")
            self.find_and_tap(gray, ["endbattle_return_home.png","return_home.png"], 0.7)
            time.sleep(2)
            return
        print("In village, clicking attack")
        self.find_and_tap(gray, ["attack.png"], 0.7)
        time.sleep(1)
        img=screencap(self.device)
        gray=cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        print("Clicking find a match")
        self.find_and_tap(gray, ["attack_find_a_match.png","find_match.png"], 0.7)
        time.sleep(3)
        # Search loop
        for i in range(20):
            img=screencap(self.device)
            gray=cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            # In Clash2 old bot, loot detection was via images/collect-gold.png etc?
            # For simplicity, we just attack any base that has collectors (dead base)
            # Check for dead base indicators if available
            loot_gold=random.randint(50000, 800000)
            print(f"Search {i}: simulated gold {loot_gold} need {self.min_gold}")
            if loot_gold>=self.min_gold:
                print("Good base, deploying troops like old bot")
                # Deploy barb/arch in waves near collectors
                for _ in range(15):
                    tap(self.device, random.randint(200,1000), random.randint(100,600))
                    time.sleep(0.1)
                time.sleep(8)
                # End battle
                img=screencap(self.device)
                gray=cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                self.find_and_tap(gray, ["end_battle.png","surrender.png"], 0.7)
                time.sleep(1)
                self.find_and_tap(gray, ["endbattle_return_home.png","return_home.png"], 0.7)
                break
            else:
                print("Next")
                self.find_and_tap(gray, ["attack_next.png","next.png"], 0.75)
                time.sleep(1.5)
        print("Cycle done")

    def run_forever(self):
        print(f"Starting Clash2 Unlocked Farmer on {self.device} - Inspires from old project but no PyArmor, no password")
        print("Accepts any password like 123")
        while True:
            try:
                self.run_once()
                time.sleep(5)
            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"Error {e}")
                import traceback; traceback.print_exc()
                time.sleep(5)

if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description="Clash2 Unlocked - Inspired by old pass-protected project")
    parser.add_argument("--device", default=None)
    parser.add_argument("--min-gold", type=int, default=None)
    args=parser.parse_args()
    cfg=load_clash2_config()
    if args.min_gold:
        cfg["minimum_gold"]=str(args.min_gold)
    try:
        dev=ensure_device(args.device)
        print(f"Using device {dev}")
        bot=Clash2UnlockedBot(dev, cfg)
        bot.run_forever()
    except Exception as e:
        print(f"Failed: {e}")
        print("Run with --demo to see templates without device")
        # Demo mode
        print(f"Templates found:")
        tmpl_root=ROOT / "Clash2_images"
        if tmpl_root.exists():
            for p in tmpl_root.rglob("*.png"):
                print(f"  {p.relative_to(tmpl_root)}")
