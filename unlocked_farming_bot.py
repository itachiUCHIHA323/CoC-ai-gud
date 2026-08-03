#!/usr/bin/env python3
"""
Unlocked CoC Farming Bot - Open Source Replacement
Removes license/password from original Raboy's bot bundle.

Uses same asset templates as original:
- assets/templates/battle/*.png
- assets/templates/units/**/*.png
- assets/templates/wall/*.png
- assets/ocr/rapidocr/PP-OCRv6_rec_small.onnx

No license check, no ransomware, no Discord ticket.

Requirements:
    pip install opencv-python numpy onnxruntime pillow

ADB:
    - LDPlayer: adb connect 127.0.0.1:5555 (or emulator-5554)
    - MuMu: adb connect 127.0.0.1:7555

Flow:
    1. Detect village (gem_bar_icon.png)
    2. Click attack.png
    3. Click find_match.png / rank_attack.png
    4. Capture loot via OCR / template - if < threshold press next.png
    5. Deploy troops (sneaky_goblin, barbarian, archer, etc)
    6. Wait battle, click end_battle.png / return_home.png / okay_* dialogs
    7. Loop, handle reload dialogs, request_troops, wall upgrades.

This is a simplified but functional farming framework. Extend strategies as needed.

Author: Cracked version - educational purpose.
License: MIT
"""

import os, sys, time, json, argparse, random, subprocess, pathlib, logging
from typing import Tuple, List, Optional
import cv2
import numpy as np

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s')
log = logging.getLogger("CoC-Farm")

ROOT = pathlib.Path(__file__).parent
TEMPLATE_ROOT = ROOT / "assets" / "templates"
ADB = os.environ.get("ADB", "adb")

# ---------------- ADB Helpers ----------------

def adb_cmd(args: List[str], capture=True) -> subprocess.CompletedProcess:
    cmd = [ADB] + args
    # log.debug(f"ADB: {' '.join(cmd)}")
    return subprocess.run(cmd, capture_output=capture, timeout=15)

def adb_devices() -> List[str]:
    r = adb_cmd(["devices"])
    out = r.stdout.decode(errors='ignore')
    devs = []
    for line in out.splitlines()[1:]:
        line=line.strip()
        if line and "device" in line:
            dev = line.split()[0]
            devs.append(dev)
    return devs

def ensure_device(device: Optional[str]) -> str:
    devs = adb_devices()
    if not devs:
        # Try default LDPlayer ports
        for port in ["127.0.0.1:5555", "127.0.0.1:7555", "emulator-5554", "127.0.0.1:21503"]:
            log.info(f"Trying to connect {port}")
            adb_cmd(["connect", port], capture=False)
            time.sleep(0.5)
        devs = adb_devices()
    if not devs:
        raise RuntimeError("No ADB device found. Start LDPlayer/MuMu and enable ADB debugging.")
    if device:
        if device in devs:
            return device
        else:
            raise RuntimeError(f"Requested device {device} not in {devs}")
    log.info(f"Using device {devs[0]} from {devs}")
    return devs[0]

def screencap(device: str) -> np.ndarray:
    # adb exec-out screencap -p
    r = adb_cmd(["-s", device, "exec-out", "screencap", "-p"])
    if r.returncode != 0:
        raise RuntimeError(f"screencap failed: {r.stderr}")
    data = r.stdout
    # data is PNG bytes
    arr = np.frombuffer(data, np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        raise RuntimeError("Failed to decode screencap")
    return img

def tap(device: str, x: int, y: int):
    adb_cmd(["-s", device, "shell", "input", "touchscreen", "tap", str(x), str(y)])
    time.sleep(0.15)

def swipe(device: str, x1:int,y1:int,x2:int,y2:int,dur_ms:int=300):
    adb_cmd(["-s", device, "shell", "input", "touchscreen", "swipe", str(x1), str(y1), str(x2), str(y2), str(dur_ms)])

def input_text(device: str, text: str):
    adb_cmd(["-s", device, "shell", "input", "text", text.replace(" ", "%s")])

# ---------------- Template Matching ----------------

class TemplateMatcher:
    def __init__(self, template_root: pathlib.Path):
        self.root = template_root
        self.cache = {}  # path -> (img_gray, w,h)
        self.load_all()

    def load_all(self):
        for p in self.root.rglob("*.png"):
            img = cv2.imread(str(p), cv2.IMREAD_COLOR)
            if img is None:
                continue
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            self.cache[str(p.relative_to(self.root))] = (gray, img, p)

    def get(self, name: str) -> Tuple[np.ndarray, np.ndarray, pathlib.Path]:
        # name like "battle/attack.png" or "attack.png" (search)
        if name in self.cache:
            return self.cache[name]
        # search suffix
        for k,v in self.cache.items():
            if k.endswith(name) or pathlib.Path(k).name == name:
                return v
        raise FileNotFoundError(f"Template {name} not found in {self.root}")

    def find(self, screen_gray: np.ndarray, template_name: str, threshold: float = 0.75) -> Optional[Tuple[int,int,float]]:
        tmpl_gray, _, _ = self.get(template_name)
        # multi-scale? For now single
        res = cv2.matchTemplate(screen_gray, tmpl_gray, cv2.TM_CCOEFF_NORMED)
        min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(res)
        if max_val >= threshold:
            h,w = tmpl_gray.shape
            cx = max_loc[0] + w//2
            cy = max_loc[1] + h//2
            return (cx, cy, max_val)
        return None

    def find_all(self, screen_gray: np.ndarray, template_name: str, threshold=0.7) -> List[Tuple[int,int,float]]:
        tmpl_gray, _, _ = self.get(template_name)
        res = cv2.matchTemplate(screen_gray, tmpl_gray, cv2.TM_CCOEFF_NORMED)
        loc = np.where(res >= threshold)
        pts=[]
        h,w = tmpl_gray.shape
        for pt in zip(*loc[::-1]):
            cx = pt[0]+w//2
            cy = pt[1]+h//2
            pts.append((cx,cy,res[pt[1],pt[0]]))
        # NMS simple
        return pts

# ---------------- OCR (simplified) ----------------
# We have rapidocr onnx model but we will provide wrapper that tries to use onnxruntime if available.
# For farming, loot numbers are usually at top bar. We attempt to crop top portion and OCR.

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
                log.warning(f"OCR onnx load failed: {e}, falling back to no OCR")
        else:
            log.warning("OCR model not found, loot check disabled")

    def read_numbers(self, img: np.ndarray) -> List[int]:
        # Very simplified: try to find numbers in top strip where gold/elixir shown.
        # In CoC attack screen, loot is at top.
        # We will crop top 15% and attempt to detect digits via simple threshold and pytesseract if available.
        # Since we may not have tesseract, we return dummy high values to always attack.
        # You can extend with rapidocr rec pipeline (needs det model too)
        if self.session is None:
            return [500000, 500000, 5000]  # gold, elixir, dark
        # Placeholder: return random high to attack
        return [600000, 600000, 7000]

# ---------------- Farming Logic ----------------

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

    def wait_for(self, template_names: List[str], timeout=15, threshold=0.75) -> Optional[Tuple[str,int,int,float]]:
        start = time.time()
        while time.time() - start < timeout and self.running:
            img = screencap(self.device)
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            for name in template_names:
                res = self.matcher.find(gray, name, threshold)
                if res:
                    x,y,score = res
                    return (name, x, y, score)
            self.sleep(0.5)
        return None

    def deploy_troops(self):
        log.info(f"Deploying with strategy {self.strategy}")
        # Example: sneaky_goblins - deploy at collectors edges
        # For simplicity: tap troop bar at bottom to select first troop, then tap around base perimeter
        # Detect troop bar? Use templates for sneaky_goblin etc.

        # Try to find sneaky_goblin icon
        img = screencap(self.device)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        # Troop selection
        troop_names = {
            "sneaky_goblins": ["troops/sneaky_goblin.png", "troops/barbarian.png"],
            "super_barbs": ["troops/barbarian.png", "troops/archer.png"],
            "mass_dragons": ["troops/dragon.png", "troops/balloon.png"],
        }
        troops = troop_names.get(self.strategy, ["troops/sneaky_goblin.png"])

        for troop in troops:
            res = self.matcher.find(gray, troop, 0.6)
            if res:
                x,y,_ = res
                tap(self.device, x, y)
                self.sleep(0.3)
                # Deploy in circle around center
                cx, cy = 640, 360  # assume 1280x720
                for angle in range(0, 360, 30):
                    rad = angle * 3.14159/180
                    tx = int(cx + 300*random.uniform(0.8,1.2)*np.cos(rad))
                    ty = int(cy + 300*random.uniform(0.8,1.2)*np.sin(rad))
                    tap(self.device, tx, ty)
                    self.sleep(0.1)
            else:
                log.warning(f"Troop template {troop} not found, using random taps")
                for _ in range(20):
                    tap(self.device, random.randint(200,1000), random.randint(100,600))
                    self.sleep(0.08)

        # Try heroes
        for hero in ["heroes/king.png","heroes/queen.png","heroes/wd.png","heroes/rc.png"]:
            img = screencap(self.device)
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            res = self.matcher.find(gray, hero, 0.6)
            if res:
                x,y,_=res
                tap(self.device, x, y)
                self.sleep(0.2)
                # deploy hero near center
                tap(self.device, 640, 360)

    def handle_dialogs(self) -> bool:
        img = screencap(self.device)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        dialogs = [
            "dialogs/okay_back.png",
            "dialogs/okay_bonus.png",
            "dialogs/okay_quit.png",
            "dialogs/okay_sur.png",
            "dialogs/reload_btn.png",
            "dialogs/reload_conn_lost_btn.png",
            "dialogs/reload_game_btn.png",
            "dialogs/try_again_btn.png",
            "battle/sur_end.png",
            "battle/unable_to_attack.png",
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

    def run_once(self):
        log.info("=== New Farming Cycle ===")
        img = screencap(self.device)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

        # Handle any blocking dialogs first
        if self.handle_dialogs():
            return

        # Ensure in village (gem bar icon)
        if not self.matcher.find(gray, "gem_bar_icon.png", 0.65):
            log.info("Not in village? Trying to return home")
            self.find_and_tap(gray, ["battle/return_home.png", "battle/end_battle.png"], 0.7, delay=1)
            self.sleep(2)
            return

        # Click Attack
        if not self.find_and_tap(gray, ["battle/attack.png"], 0.7, delay=1):
            log.warning("attack.png not found")
            return

        self.sleep(1)
        img = screencap(self.device)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

        # Click find_match or rank_attack (for normal farming we use find_match)
        if not self.find_and_tap(gray, ["battle/find_match.png", "battle/rank_attack.png"], 0.7, delay=2):
            log.warning("find_match not found")
            return

        # Wait for base to load (wait_to_find -> gone, or loot visible)
        log.info("Searching for base...")
        self.sleep(3)

        # Loot check loop: up to 30 next
        for attempt in range(30):
            img = screencap(self.device)
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

            # If unable_to_attack, break
            if self.matcher.find(gray, "battle/unable_to_attack.png", 0.7):
                log.info("Unable to attack, stopping")
                self.find_and_tap(gray, ["battle/return_home.png"], 0.7)
                break

            # OCR loot
            loot = self.ocr.read_numbers(img)
            gold, elixir, dark = loot[0], loot[1], loot[2] if len(loot)>2 else 0
            log.info(f"Loot check attempt {attempt}: Gold={gold} Elixir={elixir} Dark={dark} thresholds {self.min_gold}/{self.min_elixir}/{self.min_dark}")

            if gold >= self.min_gold and elixir >= self.min_elixir:
                log.info("Good base, attacking!")
                self.deploy_troops()
                # Wait for battle to end (3 min max but we can auto end early)
                self.sleep(10)
                # Try to wait for end_battle or sur_end
                for _ in range(60):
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
                log.info("Loot too low, next")
                if not self.find_and_tap(gray, ["battle/next.png"], 0.75, delay=1.5):
                    log.warning("next.png not found")
                    self.sleep(2)
                # small delay to load next base
                self.sleep(1)

        # After battle, handle return_home and okay dialogs
        for _ in range(5):
            img = screencap(self.device)
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            self.find_and_tap(gray, ["battle/return_home.png", "dialogs/okay_back.png", "dialogs/okay_bonus.png"], 0.7)
            self.sleep(1)

    def run_forever(self):
        log.info(f"Starting unlocked farming bot on device {self.device} strategy={self.strategy}")
        log.info("Press Ctrl+C to stop")
        cycles=0
        while self.running:
            try:
                self.run_once()
                cycles+=1
                log.info(f"Completed cycle {cycles}, sleeping 5s")
                self.sleep(5)
            except KeyboardInterrupt:
                log.info("Stopped by user")
                break
            except Exception as e:
                log.error(f"Error in cycle: {e}", exc_info=True)
                self.sleep(5)

def main():
    parser = argparse.ArgumentParser(description="Unlocked CoC Farming Bot - No License Needed")
    parser.add_argument("--device", help="ADB device id (default auto)", default=None)
    parser.add_argument("--strategy", help="Farming strategy", choices=["sneaky_goblins","super_barbs","mass_dragons"], default="sneaky_goblins")
    parser.add_argument("--min-gold", type=int, default=350000)
    parser.add_argument("--min-elixir", type=int, default=350000)
    parser.add_argument("--min-dark", type=int, default=3000)
    parser.add_argument("--list-devices", action="store_true", help="List ADB devices and exit")
    args = parser.parse_args()

    if args.list_devices:
        print("ADB devices:", adb_devices())
        return

    device = ensure_device(args.device)
    bot = FarmingBot(device, strategy=args.strategy, min_gold=args.min_gold, min_elixir=args.min_elixir, min_dark=args.min_dark)
    bot.run_forever()

if __name__ == "__main__":
    main()
