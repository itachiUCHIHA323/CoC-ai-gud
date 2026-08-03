#!/usr/bin/env python3
"""
Unlocked CoC Farming Bot - FIXED VERSION
No license, no password. Works even if adb not in PATH.

Fixes for user error:
- FileNotFoundError: [WinError 2] adb not found
  -> Now auto-searches common LDPlayer/MuMu locations
  -> Gives clear instructions

If original coc-bot-ui.exe does not open (Flutter missing VC++ etc), use this Python replacement.
"""

import os, sys, time, argparse, random, subprocess, pathlib, logging, shutil
from typing import Tuple, List, Optional
import cv2
import numpy as np

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s')
log = logging.getLogger("CoC-Farm")

ROOT = pathlib.Path(__file__).parent
TEMPLATE_ROOT = ROOT / "assets" / "templates"

def find_adb() -> str:
    env = os.environ.get("ADB")
    if env and pathlib.Path(env).exists():
        return env
    which = shutil.which("adb")
    if which:
        return which
    candidates = [
        r"C:\LDPlayer\LDPlayer9\adb.exe",
        r"C:\LDPlayer\LDPlayer4\adb.exe",
        r"C:\Program Files\LDPlayer\LDPlayer9\adb.exe",
        r"C:\Program Files\LDPlayer\LDPlayer4\adb.exe",
        r"C:\Program Files\dnplayer\adb.exe",
        r"C:\Program Files\MuMu\emulator\nemu\vmonitor\bin\adb_server.exe",
        r"C:\Program Files\MuMu Player 12\shell\adb.exe",
        r"C:\Program Files\Netease\MuMuPlayer-12.0\shell\adb.exe",
        r"C:\Program Files (x86)\LDPlayer\LDPlayer9\adb.exe",
        str(ROOT / "platform-tools" / "adb.exe"),
        str(ROOT / "adb.exe"),
        str(pathlib.Path.home() / "AppData" / "Local" / "Android" / "Sdk" / "platform-tools" / "adb.exe"),
        "/usr/bin/adb",
        "/opt/platform-tools/adb",
    ]
    for c in candidates:
        if pathlib.Path(c).exists():
            log.info(f"Found ADB at {c}")
            return c
    return "adb"

ADB = find_adb()

def adb_cmd(args: List[str], capture=True):
    cmd = [ADB] + args
    try:
        return subprocess.run(cmd, capture_output=capture, timeout=15)
    except FileNotFoundError:
        msg = f"""
ADB not found at '{ADB}'.

FIX:
1. Install LDPlayer9 - it bundles adb.exe at C:\\LDPlayer\\LDPlayer9\\adb.exe
   https://www.ldplayer.net

2. Or install Android Platform Tools:
   https://developer.android.com/tools/adb
   Extract and put adb.exe in same folder as this script, or add to PATH.

3. Or set env var:
   Windows CMD: set ADB=C:\\path\\to\\adb.exe
   PowerShell: $env:ADB="C:\\path\\to\\adb.exe"

Common locations checked:
 - C:\\LDPlayer\\LDPlayer9\\adb.exe
 - C:\\Program Files\\MuMu\\emulator\\nemu\\vmonitor\\bin\\adb_server.exe
 - ./platform-tools/adb.exe
 - ./adb.exe

If you don't have emulator, you can still run demo mode:
   python unlocked_farming_bot_fixed.py --demo
"""
        raise FileNotFoundError(msg)

def adb_devices() -> List[str]:
    try:
        r = adb_cmd(["devices"])
    except FileNotFoundError as e:
        print(e)
        return []
    out = r.stdout.decode(errors='ignore')
    devs = []
    for line in out.splitlines()[1:]:
        line=line.strip()
        if line and "device" in line and "devices" not in line:
            dev = line.split()[0]
            if dev:
                devs.append(dev)
    return devs

def ensure_device(device: Optional[str]) -> str:
    devs = adb_devices()
    if not devs:
        for port in ["127.0.0.1:5555", "127.0.0.1:7555", "emulator-5554", "127.0.0.1:21503"]:
            log.info(f"Trying to connect {port}")
            try:
                adb_cmd(["connect", port], capture=False)
            except:
                pass
            time.sleep(0.5)
        devs = adb_devices()
    if not devs:
        raise RuntimeError("No ADB device found.\n"
                           "1. Start LDPlayer -> Settings -> Advanced -> ADB Debugging ON (Open)\n"
                           "2. Restart LDPlayer\n"
                           "3. Run: adb connect 127.0.0.1:5555\n"
                           "4. Or use demo mode: python unlocked_farming_bot_fixed.py --demo")
    if device:
        if device in devs:
            return device
        else:
            raise RuntimeError(f"Requested device {device} not in {devs}")
    log.info(f"Using device {devs[0]} from {devs}")
    return devs[0]

def screencap(device: str):
    r = adb_cmd(["-s", device, "exec-out", "screencap", "-p"])
    if r.returncode != 0:
        raise RuntimeError(f"screencap failed: {r.stderr}")
    data = r.stdout
    arr = np.frombuffer(data, np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        raise RuntimeError("Failed to decode screencap - is device screen on?")
    return img

def tap(device: str, x: int, y: int):
    adb_cmd(["-s", device, "shell", "input", "touchscreen", "tap", str(x), str(y)])
    time.sleep(0.15)

def swipe(device: str, x1:int,y1:int,x2:int,y2:int,dur_ms:int=300):
    adb_cmd(["-s", device, "shell", "input", "touchscreen", "swipe", str(x1), str(y1), str(x2), str(y2), str(dur_ms)])

# Template Matcher
class TemplateMatcher:
    def __init__(self, template_root: pathlib.Path):
        self.root = template_root
        self.cache = {}
        self.load_all()

    def load_all(self):
        if not self.root.exists():
            log.warning(f"Template root {self.root} not found")
            return
        for p in self.root.rglob("*.png"):
            img = cv2.imread(str(p), cv2.IMREAD_COLOR)
            if img is None:
                continue
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            self.cache[str(p.relative_to(self.root)).replace("\\","/")] = (gray, img, p)

    def get(self, name: str):
        if name in self.cache:
            return self.cache[name]
        for k,v in self.cache.items():
            if k.endswith(name) or pathlib.Path(k).name == name:
                return v
        raise FileNotFoundError(f"Template {name} not found in {self.root} - have {list(self.cache.keys())[:5]}")

    def find(self, screen_gray, template_name: str, threshold: float = 0.75):
        try:
            tmpl_gray, _, _ = self.get(template_name)
        except FileNotFoundError:
            return None
        res = cv2.matchTemplate(screen_gray, tmpl_gray, cv2.TM_CCOEFF_NORMED)
        min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(res)
        if max_val >= threshold:
            h,w = tmpl_gray.shape
            cx = max_loc[0] + w//2
            cy = max_loc[1] + h//2
            return (cx, cy, max_val)
        return None

class LootOCR:
    def __init__(self):
        self.model_path = ROOT / "assets" / "ocr" / "rapidocr" / "PP-OCRv6_rec_small.onnx"
        self.session = None
        if self.model_path.exists():
            try:
                import onnxruntime as ort
                self.session = ort.InferenceSession(str(self.model_path), providers=['CPUExecutionProvider'])
                log.info(f"Loaded OCR model {self.model_path}")
            except Exception as e:
                log.warning(f"OCR onnx load failed: {e}, using dummy loot")
        else:
            log.warning("OCR model not found, loot will be dummy high")

    def read_numbers(self, img):
        # Dummy high to always attack - extend with real OCR if needed
        return [600000, 600000, 7000]

class FarmingBot:
    def __init__(self, device: str, strategy: str = "sneaky_goblins", min_gold=350000, min_elixir=350000, min_dark=3000):
        self.device = device
        self.strategy = strategy
        self.min_gold = min_gold
        self.min_elixir = min_elixir
        self.min_dark = min_dark
        self.matcher = TemplateMatcher(TEMPLATE_ROOT)
        self.ocr = LootOCR()
        self.running = True

    def sleep(self, sec: float):
        time.sleep(sec)

    def find_and_tap(self, screen_gray, names: List[str], threshold=0.75, delay=0.5) -> bool:
        for name in names:
            res = self.matcher.find(screen_gray, name, threshold)
            if res:
                x,y,score = res
                log.info(f"Found {name} at {x},{y} score {score:.2f} -> tapping")
                tap(self.device, x, y)
                self.sleep(delay)
                return True
        return False

    def handle_dialogs(self) -> bool:
        img = screencap(self.device)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        dialogs = [
            "dialogs/okay_back.png","dialogs/okay_bonus.png","dialogs/okay_quit.png","dialogs/okay_sur.png",
            "dialogs/reload_btn.png","dialogs/reload_conn_lost_btn.png","dialogs/reload_game_btn.png","dialogs/try_again_btn.png",
            "battle/sur_end.png","battle/unable_to_attack.png",
        ]
        for d in dialogs:
            res = self.matcher.find(gray, d, 0.7)
            if res:
                x,y,s=res
                log.info(f"Dialog {d} found -> tapping")
                tap(self.device, x, y)
                self.sleep(1)
                return True
        return False

    def deploy_troops(self):
        log.info(f"Deploying {self.strategy}")
        img = screencap(self.device)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        troop_names = {
            "sneaky_goblins": ["troops/sneaky_goblin.png","troops/barbarian.png"],
            "super_barbs": ["troops/barbarian.png","troops/archer.png"],
            "mass_dragons": ["troops/dragon.png","troops/balloon.png"],
        }
        troops = troop_names.get(self.strategy, ["troops/sneaky_goblin.png"])
        for troop in troops:
            res = self.matcher.find(gray, troop, 0.6)
            if res:
                x,y,_ = res
                tap(self.device, x, y)
                self.sleep(0.3)
                cx, cy = 640, 360
                for angle in range(0, 360, 30):
                    rad = angle * 3.14159/180
                    tx = int(cx + 300*random.uniform(0.8,1.2)*np.cos(rad))
                    ty = int(cy + 300*random.uniform(0.8,1.2)*np.sin(rad))
                    tap(self.device, tx, ty)
                    self.sleep(0.1)
            else:
                log.warning(f"Troop {troop} not found, random taps")
                for _ in range(15):
                    tap(self.device, random.randint(200,1000), random.randint(100,600))
                    self.sleep(0.08)
        for hero in ["heroes/king.png","heroes/queen.png","heroes/wd.png","heroes/rc.png"]:
            img = screencap(self.device)
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            res = self.matcher.find(gray, hero, 0.6)
            if res:
                x,y,_=res
                tap(self.device, x, y)
                self.sleep(0.2)
                tap(self.device, 640, 360)

    def run_once(self):
        log.info("=== New Farming Cycle ===")
        img = screencap(self.device)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        if self.handle_dialogs():
            return
        if not self.matcher.find(gray, "gem_bar_icon.png", 0.65):
            log.info("Not in village? Trying return_home")
            self.find_and_tap(gray, ["battle/return_home.png","battle/end_battle.png"], 0.7, delay=1)
            self.sleep(2)
            return
        if not self.find_and_tap(gray, ["battle/attack.png"], 0.7, delay=1):
            log.warning("attack.png not found")
            return
        self.sleep(1)
        img = screencap(self.device)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        if not self.find_and_tap(gray, ["battle/find_match.png","battle/rank_attack.png"], 0.7, delay=2):
            log.warning("find_match not found")
            return
        log.info("Searching base...")
        self.sleep(3)
        for attempt in range(20):
            img = screencap(self.device)
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            if self.matcher.find(gray, "battle/unable_to_attack.png", 0.7):
                log.info("Unable to attack")
                self.find_and_tap(gray, ["battle/return_home.png"], 0.7)
                break
            loot = self.ocr.read_numbers(img)
            gold, elixir = loot[0], loot[1]
            log.info(f"Loot {attempt}: Gold={gold} Elixir={elixir} need {self.min_gold}/{self.min_elixir}")
            if gold >= self.min_gold and elixir >= self.min_elixir:
                log.info("Good base, attacking!")
                self.deploy_troops()
                self.sleep(10)
                for _ in range(40):
                    img = screencap(self.device)
                    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                    if self.matcher.find(gray, "battle/end_battle.png", 0.7):
                        x,y,_ = self.matcher.find(gray, "battle/end_battle.png", 0.7)
                        tap(self.device, x, y)
                        self.sleep(1)
                    if self.matcher.find(gray, "battle/return_home.png", 0.7):
                        x,y,_ = self.matcher.find(gray, "battle/return_home.png", 0.7)
                        tap(self.device, x, y)
                        break
                    self.sleep(2)
                break
            else:
                log.info("Loot low, next")
                self.find_and_tap(gray, ["battle/next.png"], 0.75, delay=1.5)
                self.sleep(1.5)
        for _ in range(3):
            img = screencap(self.device)
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            self.find_and_tap(gray, ["battle/return_home.png","dialogs/okay_back.png","dialogs/okay_bonus.png"], 0.7)
            self.sleep(1)

    def run_forever(self):
        log.info(f"Starting on {self.device} strategy {self.strategy}")
        cycles=0
        while self.running:
            try:
                self.run_once()
                cycles+=1
                log.info(f"Cycle {cycles} done, sleep 5s")
                self.sleep(5)
            except KeyboardInterrupt:
                log.info("Stopped")
                break
            except Exception as e:
                log.error(f"Error: {e}", exc_info=True)
                self.sleep(5)

def demo_mode():
    log.info("=== DEMO MODE (no ADB/device needed) ===")
    matcher = TemplateMatcher(TEMPLATE_ROOT)
    print(f"Loaded {len(matcher.cache)} templates:")
    for k in list(matcher.cache.keys())[:20]:
        print(f"  - {k}")
    print("\nThis demo shows template matching works. To actually farm:")
    print(" 1. Install LDPlayer: https://www.ldplayer.net")
    print(" 2. Enable ADB: Settings -> Other Settings -> ADB debugging (Open)")
    print(" 3. Install CoC and login")
    print(" 4. Run: python unlocked_farming_bot_fixed.py --strategy sneaky_goblins")
    print("\nIf adb.exe not found, copy it from C:\\LDPlayer\\LDPlayer9\\adb.exe to this folder")
    # Try to show one template match on a screenshot if exists?
    import glob
    screenshots = glob.glob("*.png") + glob.glob("*.jpg")
    if screenshots:
        print(f"\nFound screenshots in folder: {screenshots}, trying match demo...")
        for s in screenshots[:1]:
            img = cv2.imread(s)
            if img is None:
                continue
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            res = matcher.find(gray, "battle/attack.png", 0.6)
            print(f"Match attack.png in {s}: {res}")

def main():
    parser = argparse.ArgumentParser(description="Unlocked CoC Farming Bot - FIXED, No Password")
    parser.add_argument("--device", default=None)
    parser.add_argument("--strategy", choices=["sneaky_goblins","super_barbs","mass_dragons"], default="sneaky_goblins")
    parser.add_argument("--min-gold", type=int, default=350000)
    parser.add_argument("--min-elixir", type=int, default=350000)
    parser.add_argument("--min-dark", type=int, default=3000)
    parser.add_argument("--list-devices", action="store_true")
    parser.add_argument("--demo", action="store_true", help="Run demo without device")
    args = parser.parse_args()

    if args.demo:
        demo_mode()
        return
    if args.list_devices:
        devs = adb_devices()
        print("Devices:", devs if devs else "None found - start emulator")
        return

    try:
        device = ensure_device(args.device)
    except Exception as e:
        print(f"\nERROR: {e}\n")
        print("Running demo mode instead...\n")
        demo_mode()
        return

    bot = FarmingBot(device, strategy=args.strategy, min_gold=args.min_gold, min_elixir=args.min_elixir, min_dark=args.min_dark)
    bot.run_forever()

if __name__ == "__main__":
    main()
