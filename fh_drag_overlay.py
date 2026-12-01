#!/usr/bin/env python3
"""
FH Drag Telemetry - drag racing timer overlay for Forza Horizon (Data Out / UDP telemetry)

Reads the game's official "Data Out" telemetry. Nothing in the game is modified.

Run:        python fh_drag_overlay.py
Demo:       python fh_drag_overlay.py --demo       (simulated telemetry, no game needed)
Self-test:  python fh_drag_overlay.py --selftest   (checks the timing logic, no window)

Default hotkeys:  O = show/hide   Shift+O = reset run   Ctrl+O = settings
"""

import copy
import datetime
import json
import math
import os
import queue
import re
import shutil
import socket
import struct
import sys
import threading
import time
from pathlib import Path

APP_NAME = "FH Drag Telemetry"
VERSION = "1.0.0"

FROZEN = getattr(sys, "frozen", False)                       # running as packaged .exe
APP_DIR = Path(sys.executable).parent if FROZEN else Path(__file__).resolve().parent
RESOURCE_DIR = Path(getattr(sys, "_MEIPASS", APP_DIR))       # bundled read-only files
DATA_DIR = Path(os.environ.get("APPDATA") or Path.home()) / APP_NAME   # user data (writable)
try:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
except OSError:
    DATA_DIR = APP_DIR

CONFIG_FILE = DATA_DIR / "drag_config.json"
BESTS_FILE = DATA_DIR / "drag_bestzeiten.json"
CARS_FILE = DATA_DIR / "autos.json"              # own names / corrections (take priority)
CAR_DB_FILE = RESOURCE_DIR / "fh6_autos.tsv"     # bundled community list car ID -> name
USER_CAR_DB_FILE = DATA_DIR / "fh6_autos.tsv"    # optional newer list placed by the user
LOG_FILE = DATA_DIR / "log.txt"
ICON_FILE = RESOURCE_DIR / "assets" / "app.ico"

# --------------------------------------------------------------------------- Units

UNITS = {
    # key: (label, factor from telemetry base unit)
    "speed": {"kmh": ("km/h", 3.6), "mph": ("mph", 2.2369363)},          # base m/s
    "dist": {"m": ("m", 1.0), "ft": ("ft", 3.2808399)},                  # base m
    "power": {"ps": ("PS", 1 / 735.49875), "hp": ("hp", 1 / 745.69987),
              "kw": ("kW", 0.001)},                                       # base W
    "torque": {"nm": ("Nm", 1.0), "lbft": ("lb-ft", 0.7375621)},         # base Nm
    "boost": {"bar": ("bar", 0.0689476), "psi": ("psi", 1.0),
              "kpa": ("kPa", 6.894757)},                                  # base psi
}
UNIT_PRESETS = {
    "metric": {"speed": "kmh", "dist": "m", "power": "ps", "torque": "nm", "boost": "bar"},
    "imperial": {"speed": "mph", "dist": "ft", "power": "hp", "torque": "lbft", "boost": "psi"},
}
KMH_PER_MPH = 1.609344

# id, meters, German label, English label
DIST_PRESETS = [
    ("60ft", 18.288, "60 ft", "60 ft"),
    ("100m", 100.0, "100 m", "100 m"),
    ("1/8mi", 201.168, "1/8 Meile", "1/8 mile"),
    ("1000ft", 304.8, "1000 ft", "1000 ft"),
    ("400m", 400.0, "400 m", "400 m"),
    ("1/4mi", 402.336, "1/4 Meile", "1/4 mile"),
    ("1/2mi", 804.672, "1/2 Meile", "1/2 mile"),
    ("1000m", 1000.0, "1000 m", "1000 m"),
    ("1mi", 1609.344, "1 Meile", "1 mile"),
    ("2mi", 3218.688, "2 Meilen", "2 miles"),
]
DIST_BY_ID = {d[0]: d for d in DIST_PRESETS}
OLD_DIST_NAMES = {"60 ft": "60ft", "1/8 Meile": "1/8mi", "1000 ft": "1000ft", "1/4 Meile": "1/4mi",
                  "1/2 Meile": "1/2mi", "1 Meile": "1mi"}

DEFAULT_HOTKEYS = {
    "toggle": {"vk": 0x4F, "mods": 0, "key": "O"},
    "reset": {"vk": 0x4F, "mods": 4, "key": "O"},      # Shift+O
    "settings": {"vk": 0x4F, "mods": 2, "key": "O"},   # Ctrl+O
    "reset_all": {"vk": 0x4F, "mods": 6, "key": "O"},  # Ctrl+Shift+O (press twice)
}
MOD_ALT, MOD_CONTROL, MOD_SHIFT, MOD_NOREPEAT = 0x1, 0x2, 0x4, 0x4000

CONFIG_VERSION = 3
DEFAULT_UNITS = {"speed": "kmh", "dist": "m", "power": "hp", "torque": "nm", "boost": "bar"}

DEFAULT_CONFIG = {
    "config_version": CONFIG_VERSION,
    "language": "en",
    "udp_port": 5300,
    "dash_offset": None,           # null = auto-detect (FH4/FH5: 244)
    "hotkeys": DEFAULT_HOTKEYS,
    "units": dict(DEFAULT_UNITS),
    "speed_intervals_kmh": [[0, 100], [0, 200], [0, 300], [0, 400], [100, 200], [200, 300], [300, 400]],
    "speed_intervals_mph": [[0, 60], [0, 100], [0, 150], [0, 200], [60, 130], [100, 150], [150, 200]],
    "distances": ["60ft", "1/8mi", "1000ft", "1/4mi", "1/2mi", "1mi"],
    "window_x": 40,
    "window_y": 40,
    "alpha": 0.93,
    "scale": 1.0,
    "start_visible": True,
    "show_live": True,
    "show_last": True,
    "show_delta": True,
    "show_trap": True,
    "show_peaks": True,
    "compact": False,
    "click_through": False,
    # Sounds (off by default)
    "sound_enabled": False,
    "sound_on_pb": True,
    "sound_on_ready": False,
    "sound_style": "chime",
    "sound_volume": "medium",
}

CLASS_NAMES = {0: "D", 1: "C", 2: "B", 3: "A", 4: "S1", 5: "S2", 6: "X"}
CLASS_COLORS = {"D": "#4fc3f7", "C": "#f2c94c", "B": "#f2994a", "A": "#eb5757",
                "S1": "#bb6bd9", "S2": "#2f80ed", "X": "#27ae60"}
DRIVE_NAMES = {0: "FWD", 1: "RWD", 2: "AWD"}

# --------------------------------------------------------------------------- Files

def load_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return copy.deepcopy(default)
    except (OSError, json.JSONDecodeError) as e:
        print(f"[Warning] could not read {path.name}: {e}")
        return copy.deepcopy(default)


def save_json(path, data):
    try:
        tmp = path.with_suffix(".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        tmp.replace(path)
    except OSError as e:
        print(f"[Warning] could not save {path.name}: {e}")


def _read_car_tsv(path, db):
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\r\n")
            if not line or line.startswith("#") or "\t" not in line:
                continue
            ordinal, name = line.split("\t", 1)
            if ordinal.strip().isdigit() and name.strip():
                db[ordinal.strip()] = name.strip()


def load_car_db(path=None):
    """Bundled car list, extended/overridden by a newer list in the data folder (if present)."""
    db = {}
    paths = [path] if path else [CAR_DB_FILE, USER_CAR_DB_FILE]
    for p in paths:
        if p and Path(p).exists():
            try:
                _read_car_tsv(p, db)
            except OSError as e:
                print(f"[Warning] car list {Path(p).name} could not be read: {e}")
    if not db:
        print("[Warning] no car list found - cars are shown by ID")
    return db


def migrate_legacy_files():
    """Older versions stored data next to the script. Copy it once into the data folder."""
    if DATA_DIR == APP_DIR:
        return
    for name in ("drag_config.json", "drag_bestzeiten.json", "autos.json"):
        old, new = APP_DIR / name, DATA_DIR / name
        if old.exists() and not new.exists():
            try:
                shutil.copy2(old, new)
                print(f"[Info] copied {name} from the program folder to {DATA_DIR}")
            except OSError as e:
                print(f"[Warning] could not copy {name}: {e}")


class _Tee:
    """Writes console output to the log file as well (the .exe has no console)."""

    def __init__(self, stream, logf):
        self.stream, self.logf = stream, logf

    def write(self, s):
        try:
            if self.stream:
                self.stream.write(s)
        except Exception:
            pass
        try:
            self.logf.write(s)
            self.logf.flush()
        except Exception:
            pass

    def flush(self):
        for s in (self.stream, self.logf):
            try:
                if s:
                    s.flush()
            except Exception:
                pass


def setup_logging():
    try:
        if LOG_FILE.exists() and LOG_FILE.stat().st_size > 512 * 1024:
            LOG_FILE.replace(LOG_FILE.with_suffix(".old.txt"))
        logf = open(LOG_FILE, "a", encoding="utf-8")
    except OSError:
        return
    logf.write(f"\n===== {APP_NAME} {VERSION} started {datetime.datetime.now():%Y-%m-%d %H:%M:%S} =====\n")
    sys.stdout = _Tee(sys.stdout, logf)
    sys.stderr = _Tee(sys.stderr, logf)

    def hook(exc_type, exc, tb):
        import traceback
        print("[Crash] " + "".join(traceback.format_exception(exc_type, exc, tb)))
    sys.excepthook = hook


def single_instance():
    """Returns True if this is the only running instance. Otherwise asks the running one to show itself."""
    try:
        import ctypes
        k = ctypes.windll.kernel32
        k.CreateMutexW.restype = ctypes.c_void_p
        k.CreateEventW.restype = ctypes.c_void_p
        single_instance._mutex = k.CreateMutexW(None, False, "Local\\FHDragTelemetry_Instance")
        already = k.GetLastError() == 183   # ERROR_ALREADY_EXISTS
        single_instance._event = k.CreateEventW(None, False, False, "Local\\FHDragTelemetry_Show")
        if already:
            k.SetEvent(ctypes.c_void_p(single_instance._event))
            return False
    except Exception as e:
        print(f"[Warning] single-instance check failed: {e}")
    return True


def watch_show_requests(out_queue):
    """Thread: waits for a second start of the app and asks the UI to show the overlay."""
    try:
        import ctypes
        k = ctypes.windll.kernel32
        ev = getattr(single_instance, "_event", None)
        if not ev:
            return
        while True:
            if k.WaitForSingleObject(ctypes.c_void_p(ev), 0xFFFFFFFF) == 0:
                out_queue.put("show")
    except Exception as e:
        print(f"[Warning] show-request watcher stopped: {e}")


def load_config():
    cfg = copy.deepcopy(DEFAULT_CONFIG)
    user = load_json(CONFIG_FILE, {})
    if isinstance(user, dict):
        # Migrate older config versions
        user.pop("hotkey_char", None)
        if "speed_intervals" in user:
            user.setdefault("speed_intervals_kmh", user.pop("speed_intervals"))
        if user.get("distances") and isinstance(user["distances"][0], list):
            by_m = {round(d[1], 2): d[0] for d in DIST_PRESETS}
            user["distances"] = [by_m[round(m, 2)] for _, m in user["distances"] if round(m, 2) in by_m]
        if user.get("alpha") == 0.9:
            user["alpha"] = DEFAULT_CONFIG["alpha"]
        if user.get("config_version", 1) < CONFIG_VERSION:
            # v3: sounds are off by default (old builds beeped), English unit labels by default
            user.pop("beep_on_best", None)
            user["sound_enabled"] = False
            units = user.get("units")
            if isinstance(units, dict):
                if units.get("power") == "ps":
                    units["power"] = "hp"
            user["config_version"] = CONFIG_VERSION
        for k in ("hotkeys", "units"):
            if isinstance(user.get(k), dict):
                merged = copy.deepcopy(DEFAULT_CONFIG[k])
                merged.update(user[k])
                user[k] = merged
        cfg.update(user)
    cfg.pop("beep_on_best", None)
    save_json(CONFIG_FILE, cfg)
    return cfg


def migrate_bests(bests):
    for entry in bests.values():
        for part in ("times", "traps"):
            d = entry.get(part, {})
            for old, new in OLD_DIST_NAMES.items():
                if old in d and new not in d:
                    d[new] = d.pop(old)
    return bests


# --------------------------------------------------------------------------- Telemetry

SIZE_TO_DASH = {311: 232, 324: 244, 331: 232}
_MIN_DASH_LEN = 79


class DashDetector:
    """Finds where the 'dash' block starts in the packet (depends on game/version)."""

    def __init__(self, forced=None):
        self.forced = forced
        self.verified = {}

    def offset_for(self, data):
        if self.forced is not None:
            return self.forced
        n = len(data)
        if n in SIZE_TO_DASH:
            return SIZE_TO_DASH[n]
        if n in self.verified:
            return self.verified[n]
        vx, vy, vz = struct.unpack_from("<fff", data, 32)
        vmag = math.sqrt(vx * vx + vy * vy + vz * vz)
        if vmag > 2.0:
            for off in (244, 232, 256):
                if n >= off + _MIN_DASH_LEN:
                    speed = struct.unpack_from("<f", data, off + 12)[0]
                    if abs(speed - vmag) < 0.5:
                        self.verified[n] = off
                        print(f"[Info] unknown packet size {n} B -> dash offset {off} detected")
                        return off
        return 244 if n >= 244 + _MIN_DASH_LEN else 232


def parse_packet(data, dash):
    if len(data) < 232 or len(data) < dash + _MIN_DASH_LEN:
        return None
    race_on, ts, max_rpm, idle_rpm, rpm = struct.unpack_from("<iIfff", data, 0)
    ax, ay, az = struct.unpack_from("<fff", data, 20)
    slip = struct.unpack_from("<4f", data, 84)
    ordinal, cls, pi, drive, cyl = struct.unpack_from("<5i", data, 212)
    px, py, pz, speed, power, torque = struct.unpack_from("<6f", data, dash)
    boost, fuel, dist = struct.unpack_from("<3f", data, dash + 40)
    accel, brake, clutch, hb, gear, steer = struct.unpack_from("<5Bb", data, dash + 71)
    return {
        "race_on": race_on, "ts": ts, "max_rpm": max_rpm, "idle_rpm": idle_rpm, "rpm": rpm,
        "accel_x": ax, "accel_y": ay, "accel_z": az, "slip": slip,
        "ordinal": ordinal, "cls": cls, "pi": pi, "drive": drive, "cyl": cyl,
        "pos": (px, py, pz), "speed": speed, "power": power, "torque": torque,
        "boost": boost, "fuel": fuel, "dist": dist,
        "throttle": accel, "brake": brake, "clutch": clutch, "handbrake": hb, "gear": gear, "steer": steer,
    }


def build_packet(ts_ms, speed, accel_z=0.0, rpm=3000.0, max_rpm=8000.0, power=0.0,
                 torque=0.0, boost=0.0, gear=1, throttle=0, brake=0, pos=(0.0, 0.0, 0.0),
                 slip=0.0, ordinal=9999, cls=6, pi=999, drive=2, cyl=8, race_on=1, steer=0):
    """Builds a packet in FH4/FH5 format (324 bytes). Used by demo and self-test."""
    buf = bytearray(324)
    struct.pack_into("<iIfff", buf, 0, race_on, int(ts_ms) & 0xFFFFFFFF, max_rpm, 900.0, rpm)
    struct.pack_into("<fff", buf, 20, 0.0, 0.0, accel_z)
    struct.pack_into("<fff", buf, 32, 0.0, 0.0, speed)
    struct.pack_into("<4f", buf, 84, slip, slip, slip, slip)
    struct.pack_into("<5i", buf, 212, ordinal, cls, pi, drive, cyl)
    struct.pack_into("<6f", buf, 244, pos[0], pos[1], pos[2], speed, power, torque)
    struct.pack_into("<f", buf, 244 + 40, boost)
    struct.pack_into("<5Bb", buf, 244 + 71, throttle, brake, 0, 0, gear, max(-127, min(127, int(steer))))
    return bytes(buf)


# --------------------------------------------------------------------------- Timing logic

def _interp_t(t1, v1, t2, v2, target):
    if v2 == v1:
        return t2
    return t1 + (target - v1) / (v2 - v1) * (t2 - t1)


def interval_key(a, b, unit_label):
    return f"{a}-{b} {unit_label}"


class DragEngine:
    STOP_KMH = 0.5        # below this the car counts as standing
    ARM_S = 0.25          # standing time until a run is armed
    ZERO_KMH = 0.05
    ABORT_DROP_KMH = 25   # run ends this far below its top speed

    def __init__(self, speed_intervals, distance_ids, bests_path=BESTS_FILE, cars=None,
                 car_db=None, speed_unit="kmh"):
        self.lock = threading.Lock()
        self.car_db = car_db or {}
        self.cars = cars or {}
        self.bests_path = bests_path
        self.bests = migrate_bests(load_json(bests_path, {})) if bests_path else {}
        self.packets = 0
        self.last_packet_wall = 0.0
        self.paused = False
        self.live = None
        self.car_key = None
        self.car_info = None
        self.prev = None
        self.roll_start = {}
        self.still_since = None
        self.zero_t = None
        self.state = "warte"
        self.status = ("st_wait_data", {})
        self.last = {}
        self.best_events = 0
        self.ready_events = 0
        self._peak_dirty = False
        self._configure(speed_intervals, distance_ids, speed_unit)
        self._new_run_data()

    # ---- helpers
    def _configure(self, speed_intervals, distance_ids, speed_unit):
        self.speed_unit = speed_unit
        self.unit_label, self.unit_factor = UNITS["speed"][speed_unit]
        self.intervals = [(int(a), int(b)) for a, b in speed_intervals]
        self.distances = [(d, DIST_BY_ID[d][1]) for d in distance_ids if d in DIST_BY_ID]
        self.interval_keys = [interval_key(a, b, self.unit_label) for a, b in self.intervals]

    def _new_run_data(self):
        self.cur = {}          # metric -> time (s)
        self.cur_trap = {}     # distance -> trap speed (km/h)
        self.cur_delta = {}    # metric -> difference to previous best (s)
        self.new_best = set()
        self.run_t0 = None
        self.run_dist = 0.0
        self.run_elapsed = 0.0
        self.peak = {"kmh": 0.0, "g": 0.0, "w": 0.0, "nm": 0.0, "psi": 0.0}

    def _best_entry(self):
        if self.car_key is None:
            return None
        e = self.bests.setdefault(self.car_key, {"times": {}, "traps": {}})
        e.setdefault("times", {})
        e.setdefault("traps", {})
        e["name"] = (self.car_info or {}).get("name") or f"ID {self.car_key}"
        return e

    def _save_bests(self):
        if self.bests_path:
            save_json(self.bests_path, self.bests)

    def _record(self, key, value, trap=None):
        self.cur[key] = value
        if trap is not None:
            self.cur_trap[key] = trap
        e = self._best_entry()
        if e is None:
            return
        old = e["times"].get(key)
        self.cur_delta[key] = None if old is None else value - old
        if old is None or value < old:
            e["times"][key] = round(value, 6)
            if trap is not None:
                e["traps"][key] = round(trap, 4)
            self.new_best.add(key)
            self.best_events += 1
            self._save_bests()

    def _finish(self, key):
        if self.cur:
            self.last = {"times": dict(self.cur), "traps": dict(self.cur_trap)}
        self.state = "fertig"
        self.status = (key, {})
        self._flush_peak()

    def _abort(self, key, **kw):
        if self.cur:  # values measured up to now were valid -> keep
            self.last = {"times": dict(self.cur), "traps": dict(self.cur_trap)}
        self.state = "abgebrochen"
        self.status = (key, kw)
        self.run_t0 = None
        self._flush_peak()

    def _flush_peak(self):
        if self._peak_dirty:
            self._peak_dirty = False
            self._save_bests()

    def car_name(self, ordinal):
        return self.cars.get(str(ordinal)) or self.car_db.get(str(ordinal))

    # ---- public
    def feed(self, p):
        with self.lock:
            self._feed(p)

    def reconfigure(self, speed_intervals, distance_ids, speed_unit):
        with self.lock:
            self._configure(speed_intervals, distance_ids, speed_unit)
            self._new_run_data()
            self.last = {}
            self.roll_start.clear()
            if self.state == "läuft":
                self.state = "warte"
            self.status = ("st_stop", {})

    def set_car_name(self, name):
        with self.lock:
            if not self.car_info or not name:
                return
            self.cars[str(self.car_info["ordinal"])] = name
            self.car_info["name"] = name
            if self.car_key in self.bests:
                self.bests[self.car_key]["name"] = name
                self._save_bests()
            cars = dict(self.cars)
        save_json(CARS_FILE, cars)

    def reset_run(self):
        with self.lock:
            self._new_run_data()
            self.roll_start.clear()
            self.state = "warte"
            self.status = ("st_reset", {})

    def _backup_bests(self):
        """Keeps a copy of the best times before anything is deleted."""
        if self.bests_path and self.bests:
            save_json(Path(str(self.bests_path).replace(".json", ".backup.json")), self.bests)

    def clear_bests_current_car(self):
        with self.lock:
            e = self.bests.get(self.car_key)
            if e:
                self._backup_bests()
                e["times"], e["traps"] = {}, {}
                self._save_bests()
            self.new_best.clear()
            self.cur_delta.clear()

    def reset_all_current_car(self):
        """Clears everything shown for the current car: run, last run, peaks, best times, measured power."""
        with self.lock:
            e = self.bests.get(self.car_key)
            if e:
                self._backup_bests()
                e["times"], e["traps"] = {}, {}
                e.pop("peak_power_w", None)
                self._save_bests()
            self._new_run_data()
            self.last = {}
            self.roll_start.clear()
            self.state = "warte"
            self.status = ("st_reset_all", {})

    def clear_all_bests(self):
        """Deletes the best times of every car (a backup is kept)."""
        with self.lock:
            self._backup_bests()
            self.bests = {}
            self._save_bests()
            self._new_run_data()
            self.last = {}
            self.roll_start.clear()
            self.state = "warte"
            self.status = ("st_reset_all", {})

    def snapshot(self):
        with self.lock:
            empty = {"times": {}, "traps": {}}
            best = self.bests.get(self.car_key, empty) if self.car_key else empty
            return {
                "packets": self.packets,
                "age": time.time() - self.last_packet_wall if self.packets else None,
                "paused": self.paused,
                "live": dict(self.live) if self.live else None,
                "car": dict(self.car_info) if self.car_info else None,
                "car_peak_w": best.get("peak_power_w"),
                "state": self.state, "status": self.status,
                "cur": dict(self.cur), "cur_trap": dict(self.cur_trap), "cur_delta": dict(self.cur_delta),
                "last": copy.deepcopy(self.last),
                "best": {"times": dict(best.get("times", {})), "traps": dict(best.get("traps", {}))},
                "new_best": set(self.new_best),
                "run_dist": self.run_dist, "run_elapsed": self.run_elapsed,
                "peak": dict(self.peak), "best_events": self.best_events,
                "ready_events": self.ready_events,
            }

    # ---- core
    def _feed(self, p):
        self.packets += 1
        self.last_packet_wall = time.time()
        if not p["race_on"]:
            self.paused = True
            self.prev = None
            if self.state == "läuft":
                self._abort("st_abort_pause")
            return
        self.paused = False

        t = p["ts"] / 1000.0
        v = p["speed"] * 3.6                    # km/h for internal logic
        vu = p["speed"] * self.unit_factor      # chosen speed unit for intervals
        pos = p["pos"]

        key = f"{p['ordinal']}|{p['pi']}"
        if key != self.car_key:
            if self.state == "läuft":
                self._abort("st_abort_car")
            self._flush_peak()
            self.car_key = key
            self.car_info = {
                "ordinal": p["ordinal"], "name": self.car_name(p["ordinal"]),
                "cls": CLASS_NAMES.get(p["cls"], str(p["cls"])), "pi": p["pi"],
                "drive": DRIVE_NAMES.get(p["drive"], str(p["drive"])), "cyl": p["cyl"],
                "max_rpm": p["max_rpm"],
            }
            self._new_run_data()
            self.last = {}
            self.roll_start.clear()
            self.state = "warte"
            self.status = ("st_newcar", {})
            self.prev = None

        # Highest power measured at (nearly) full throttle = the car's power output
        if p["throttle"] > 230 and p["power"] > 0:
            e = self._best_entry()
            if p["power"] > e.get("peak_power_w", 0) * 1.001:
                e["peak_power_w"] = round(p["power"], 1)
                self._peak_dirty = True

        self.live = {
            "ms": p["speed"], "rpm": p["rpm"], "max_rpm": p["max_rpm"], "gear": p["gear"],
            "w": max(0.0, p["power"]), "nm": max(0.0, p["torque"]), "psi": p["boost"],
            "throttle": p["throttle"] / 2.55, "brake": p["brake"] / 2.55,
            "steer": max(-1.0, min(1.0, p.get("steer", 0) / 127.0)),   # -1 = full left, +1 = full right
            "g": p["accel_z"] / 9.81, "slip": max(abs(s) for s in p["slip"]),
        }

        prev = self.prev
        if prev is not None:
            dt = t - prev[0]
            if -1.0 < dt <= 0:
                # duplicate/late packet (game often sends several packets per physics tick)
                return
            jump = math.dist(pos, prev[2])
            dv = abs(v - prev[1])
            expected = max(v, prev[1]) / 3.6 * max(dt, 0)
            reason = None
            if dt < 0:
                reason = ("r_time_back", {})
            elif dt > 1.0:
                reason = ("r_gap", {"s": f"{dt:.1f}"})
            elif jump > expected * 3 + 30:
                reason = ("r_pos", {"m": f"{jump:.0f}"})
            elif dv > 40 + 300 * dt:
                reason = ("r_speed", {"v": f"{dv:.0f}"})
            if reason:
                print(f"[Info] measurement interrupted: {reason[0]} (dt={dt * 1000:.0f} ms, "
                      f"move={jump:.1f} m, dv={dv:.1f} km/h)")
                if self.state == "läuft":
                    self._abort("st_abort_jump", reason=reason)
                self.roll_start.clear()
                prev = None

        if prev is not None:
            self._rolling(prev, t, vu)
            if self.state == "läuft":
                self._run_step(prev, t, v, vu, p)
            elif self.state == "bereit" and v >= self.STOP_KMH:
                self._start_run(prev, t, v, vu, p)

        self._arm(t, v)
        self.prev = (t, v, pos, vu)

    def _arm(self, t, v):
        if v < self.ZERO_KMH:
            self.zero_t = t
        if v < self.STOP_KMH:
            if self.still_since is None:
                self.still_since = t
            if self.state != "läuft" and t - self.still_since >= self.ARM_S and self.state != "bereit":
                self.state = "bereit"
                self.status = ("st_ready", {})
                self.ready_events += 1
        else:
            self.still_since = None

    def _start_run(self, prev, t, v, vu, p):
        keep_last = self.last
        self._new_run_data()
        self.last = keep_last
        self.roll_start.clear()
        self.run_t0 = self.zero_t if (self.zero_t is not None and prev[0] - self.zero_t < 1.0) else prev[0]
        self.state = "läuft"
        self.status = ("st_running", {})
        self._run_step(prev, t, v, vu, p)

    def _rolling(self, prev, t, vu):
        t1, u1 = prev[0], prev[3]
        for (a, b), k in zip(self.intervals, self.interval_keys):
            if a == 0:
                continue
            if u1 < a <= vu:
                self.roll_start[k] = _interp_t(t1, u1, t, vu, a)
            if k in self.roll_start:
                if vu < a - 2:
                    del self.roll_start[k]
                elif u1 < b <= vu:
                    self._record(k, _interp_t(t1, u1, t, vu, b) - self.roll_start.pop(k))

    def _run_step(self, prev, t, v, vu, p):
        t1, v1, u1 = prev[0], prev[1], prev[3]
        dt = t - t1
        d1 = self.run_dist
        self.run_dist += (v1 + v) / 2.0 / 3.6 * dt
        d2 = self.run_dist
        self.run_elapsed = t - self.run_t0

        for (a, b), k in zip(self.intervals, self.interval_keys):
            if a == 0 and k not in self.cur and u1 < b <= vu:
                self._record(k, _interp_t(t1, u1, t, vu, b) - self.run_t0)

        for name, d in self.distances:
            if name not in self.cur and d1 < d <= d2:
                frac = (d - d1) / (d2 - d1) if d2 > d1 else 1.0
                self._record(name, t1 + frac * dt - self.run_t0, v1 + frac * (v - v1))

        pk = self.peak
        pk["kmh"] = max(pk["kmh"], v)
        pk["g"] = max(pk["g"], p["accel_z"] / 9.81)
        pk["w"] = max(pk["w"], p["power"])
        pk["nm"] = max(pk["nm"], p["torque"])
        pk["psi"] = max(pk["psi"], p["boost"])

        max_d = max((d for _, d in self.distances), default=0)
        if v < 1.0 and self.run_elapsed > 0.5:
            self._finish("st_done_stop")
        elif v < pk["kmh"] - self.ABORT_DROP_KMH:
            self._finish("st_done_brake")
        elif d2 >= max_d and all(k in self.cur or vu < b for (a, b), k in zip(self.intervals, self.interval_keys)
                                 if a == 0) and v < pk["kmh"] - 5:
            self._finish("st_done")


# --------------------------------------------------------------------------- UDP

class UdpListener:
    def __init__(self, engine, detector):
        self.engine, self.detector = engine, detector
        self.sock = None
        self.port = None
        self.error = None

    def start(self, port):
        self.stop()
        self.port = port
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.bind(("0.0.0.0", port))
        except OSError as e:
            self.error = str(e)
            print(f"[Error] UDP port {port} not available: {e}")
            sock.close()
            return
        self.error = None
        self.sock = sock
        print(f"[Info] listening on UDP port {port}")
        threading.Thread(target=self._loop, args=(sock,), daemon=True).start()

    def stop(self):
        if self.sock:
            try:
                self.sock.close()
            except OSError:
                pass
            self.sock = None

    def _loop(self, sock):
        while True:
            try:
                data, _ = sock.recvfrom(2048)
            except OSError:
                break
            if len(data) < 232:
                continue
            p = parse_packet(data, self.detector.offset_for(data))
            if p:
                self.engine.feed(p)


def demo_thread(port, stop_event):
    """Sends simulated telemetry: standstill, full throttle for ~1 mile, braking, repeat."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    m, P, grip, k = 1500.0, 900_000.0, 11.0, 3.55e-4
    gear_tops = [70, 120, 170, 230, 300, 370, 999]
    ts, v, x = 1000.0, 0.0, 0.0
    phase, phase_t = "stand", 0.0
    dt = 1 / 60
    while not stop_event.is_set():
        a, throttle, brake = 0.0, 0, 0
        if phase == "stand":
            v, x = 0.0, 0.0
            if phase_t > 2.0:
                phase, phase_t = "gas", 0.0
        elif phase == "gas":
            throttle = 255
            a = min(grip, P / (m * max(v, 0.1))) - k * v * v
            if x > 1700:
                phase, phase_t = "brake", 0.0
        elif phase == "brake":
            brake = 255
            a = -9.0
            if v <= 0:
                v, phase, phase_t = 0.0, "stand", 0.0
        v = max(0.0, v + a * dt)
        x += v * dt
        kmh = v * 3.6
        gear = next(i + 1 for i, top in enumerate(gear_tops) if kmh < top)
        lo = gear_tops[gear - 2] if gear > 1 else 0
        hi = gear_tops[gear - 1] if gear < len(gear_tops) else 450
        rpm = 3500 + 4300 * min(1.0, (kmh - lo) / max(1, hi - lo)) if throttle else 1000
        power = min(P, m * grip * v) if throttle else 0.0
        torque = power / max(rpm * 2 * math.pi / 60, 1)
        pkt = build_packet(ts, v, accel_z=a, rpm=rpm, power=power, torque=torque,
                           boost=22.0 if throttle else -10.0, gear=gear, throttle=throttle,
                           brake=brake, pos=(0.0, 0.0, x), slip=0.3 if kmh < 40 and throttle else 0.05,
                           steer=int(math.sin(ts / 700.0) * (18 if throttle else 45)))   # small corrections
        try:
            sock.sendto(pkt, ("127.0.0.1", port))
        except OSError:
            pass
        ts += dt * 1000
        phase_t += dt
        time.sleep(dt)


# --------------------------------------------------------------------------- Hotkeys (Win32)

_VK_NAMES = {0x20: "Space", 0x2D: "Insert", 0x2E: "Delete", 0x24: "Home", 0x23: "End",
             0x21: "PgUp", 0x22: "PgDn", 0x13: "Pause", 0x91: "ScrollLock", 0x09: "Tab",
             0x26: "Up", 0x28: "Down", 0x25: "Left", 0x27: "Right", 0x6A: "Num*",
             0x6B: "Num+", 0x6D: "Num-", 0x6E: "Num.", 0x6F: "Num/"}
_VK_NAMES.update({0x70 + i: f"F{i + 1}" for i in range(24)})
_VK_NAMES.update({0x60 + i: f"Num{i}" for i in range(10)})
MODIFIER_VKS = {0x10, 0x11, 0x12, 0x5B, 0x5C, 0xA0, 0xA1, 0xA2, 0xA3, 0xA4, 0xA5, 0x14}


def vk_key_name(vk):
    if vk in _VK_NAMES:
        return _VK_NAMES[vk]
    try:
        import ctypes
        ch = ctypes.windll.user32.MapVirtualKeyW(vk, 2) & 0x7FFF
        if ch and chr(ch).isprintable() and not chr(ch).isspace():
            return chr(ch).upper()
    except Exception:
        pass
    return f"VK{vk:02X}"


class HotkeyManager:
    """Global hotkeys via RegisterHotKey on a dedicated thread; can be changed at runtime."""
    WM_HOTKEY, WM_APP_UPDATE = 0x0312, 0x8001

    def __init__(self, out_queue):
        self.q = out_queue
        self.lock = threading.Lock()
        self.pending = {}
        self.failed = []
        self.tid = None
        self._ready = threading.Event()
        threading.Thread(target=self._run, daemon=True).start()
        self._ready.wait(2)

    def set(self, bindings):
        """bindings: name -> {"vk", "mods"}; empty dict = suspend all."""
        with self.lock:
            self.pending = {n: (b["vk"], b["mods"]) for n, b in bindings.items() if b and b.get("vk")}
        if self.tid:
            import ctypes
            from ctypes import wintypes
            pt = ctypes.windll.user32.PostThreadMessageW
            pt.argtypes = [wintypes.DWORD, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
            pt(self.tid, self.WM_APP_UPDATE, 0, 0)

    def _run(self):
        import ctypes
        from ctypes import wintypes
        u, k = ctypes.windll.user32, ctypes.windll.kernel32
        msg = wintypes.MSG()
        u.PeekMessageW(ctypes.byref(msg), None, 0, 0, 0)  # create message queue
        self.tid = k.GetCurrentThreadId()
        self._ready.set()
        ids = {}
        while u.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            if msg.message == self.WM_HOTKEY:
                name = ids.get(msg.wParam)
                if name:
                    self.q.put(name)
            elif msg.message == self.WM_APP_UPDATE:
                for i in ids:
                    u.UnregisterHotKey(None, i)
                ids, failed = {}, []
                with self.lock:
                    pend = dict(self.pending)
                for i, (name, (vk, mods)) in enumerate(pend.items(), start=1):
                    if u.RegisterHotKey(None, i, mods | MOD_NOREPEAT, vk):
                        ids[i] = name
                    else:
                        failed.append(name)
                        print(f"[Warning] hotkey '{name}' could not be registered (in use?)")
                self.failed = failed


# --------------------------------------------------------------------------- Sounds

SOUND_DIR = DATA_DIR / "sounds"
SOUND_STYLES = ("chime", "digital", "soft")
SOUND_VOLUMES = {"low": 0.25, "medium": 0.5, "high": 0.9}
# event -> list of (frequency Hz, start s, length s)
SOUND_EVENTS = {
    "pb": [(659.25, 0.00, 0.55), (830.61, 0.11, 0.55), (987.77, 0.22, 0.80)],   # rising E-major chime
    "ready": [(880.00, 0.00, 0.18), (1318.51, 0.12, 0.30)],                     # short two-tone cue
}


def _synth_wav(path, event, style, volume):
    import array
    import wave
    sr = 44100
    notes = SOUND_EVENTS[event]
    total = max(start + length for _, start, length in notes) + 0.05
    buf = [0.0] * int(sr * total)
    decay = {"chime": 5.0, "digital": 14.0, "soft": 7.0}[style]
    for freq, start, length in notes:
        s0, n = int(start * sr), int(length * sr)
        for i in range(n):
            t = i / sr
            env = min(1.0, t / 0.004) * math.exp(-t * decay)
            ph = 2 * math.pi * freq * t
            if style == "chime":      # bell: fundamental + fading overtones
                v = math.sin(ph) + 0.35 * math.sin(2 * ph) * math.exp(-t * 9) + 0.12 * math.sin(3.01 * ph)
            elif style == "digital":  # retro bleep: square-ish
                v = math.sin(ph) + 0.33 * math.sin(3 * ph) + 0.2 * math.sin(5 * ph)
            else:                     # soft: pure sine, slow attack
                v = math.sin(ph) * min(1.0, t / 0.02)
            if s0 + i < len(buf):
                buf[s0 + i] += v * env
    peak = max(1e-9, max(abs(x) for x in buf))
    gain = SOUND_VOLUMES.get(volume, 0.5) * 0.9 / peak
    data = array.array("h", (int(max(-1.0, min(1.0, x * gain)) * 32767) for x in buf))
    SOUND_DIR.mkdir(exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(data.tobytes())


def play_sound(event, style="chime", volume="medium"):
    """Plays a generated sound effect asynchronously (files are cached in ./sounds)."""
    if event not in SOUND_EVENTS:
        return
    style = style if style in SOUND_STYLES else "chime"
    path = SOUND_DIR / f"{event}_{style}_{volume}.wav"

    def worker():
        try:
            if not path.exists():
                _synth_wav(path, event, style, volume)
            import winsound
            winsound.PlaySound(str(path), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
        except Exception as e:
            print(f"[Warning] sound could not be played: {e}")

    threading.Thread(target=worker, daemon=True).start()


def fmt_t(x):
    return f"{x:.3f}" if x is not None else "—"


# --------------------------------------------------------------------------- Self-test

def selftest():
    """Constant acceleration of 5 m/s^2 -> exact target values are known analytically."""
    a = 5.0
    dist_ids = ["60ft", "1/8mi", "1000ft", "1/4mi", "1/2mi", "1mi"]
    ok = True

    for unit in ("kmh", "mph"):
        intervals = DEFAULT_CONFIG[f"speed_intervals_{unit}"]
        eng = DragEngine(intervals, dist_ids, bests_path=None, speed_unit=unit)
        det = DashDetector()
        ts = 10_000.0
        dt = 1000 / 60
        counter = [0]

        def send(ms, v, x):
            p = parse_packet(build_packet(ms, v, accel_z=a, pos=(0, 0, x), throttle=255, power=v * 9000),
                             det.offset_for(bytes(324)))
            eng.feed(p)
            counter[0] += 1
            if counter[0] % 3 == 0:      # duplicate packets with same timestamp (as in game)
                eng.feed(p)

        for _ in range(30):
            send(ts, 0.0, 0.0)
            ts += dt
        t_start = ts
        while True:
            tt = (ts - t_start) / 1000
            v, x = a * tt, 0.5 * a * tt * tt
            if x > 1700:
                break
            send(ts, v, x)
            ts += dt
        while v > 0:
            v = max(0.0, v - 9.0 * dt / 1000)
            x += v * dt / 1000
            send(ts, v, x)
            ts += dt

        s = eng.snapshot()
        label, factor = UNITS["speed"][unit]
        expected = {interval_key(lo, hi, label): (hi - lo) / factor / a for lo, hi in intervals}
        if unit == "kmh":
            expected.update({d: math.sqrt(2 * DIST_BY_ID[d][1] / a) for d in dist_ids})
        print(f"--- {label} ---")
        print(f"{'metric':<15}{'measured':>10}{'target':>10}{'diff ms':>9}")
        for k, want in expected.items():
            got = s["last"].get("times", {}).get(k)
            diff = None if got is None else (got - want) * 1000
            good = diff is not None and abs(diff) < 10
            ok &= good
            print(f"{k:<15}{fmt_t(got):>10}{want:>10.3f}{'' if diff is None else f'{diff:+.1f}':>9}  "
                  f"{'OK' if good else 'FAIL'}")
        good = s["state"] == "fertig"
        ok &= good
        print(f"run not discarded despite duplicate packets: {'OK' if good else 'FAIL ' + str(s['status'])}")
        if unit == "kmh":
            trap = s["last"]["traps"].get("1/4mi")
            want_trap = a * math.sqrt(2 * 402.336 / a) * 3.6
            good = trap is not None and abs(trap - want_trap) < 0.5
            ok &= good
            print(f"trap 1/4 mile: {trap:.1f} km/h (target {want_trap:.1f})  {'OK' if good else 'FAIL'}")
            good = s["car_peak_w"] is not None and s["car_peak_w"] > 900_000
            ok &= good
            print(f"car peak power measured: {s['car_peak_w']} W  {'OK' if good else 'FAIL'}")
            eng.reset_all_current_car()
            s2 = eng.snapshot()
            good = (not s2["best"]["times"] and not s2["last"] and not s2["cur"]
                    and s2["car_peak_w"] is None and s2["status"][0] == "st_reset_all")
            ok &= good
            print(f"reset all (current car): {'OK' if good else 'FAIL'}")

    det2 = DashDetector()
    good = det2.offset_for(build_packet(0, 30.0) + bytes(20)) == 244
    ok &= good
    print(f"dash offset auto-detect for 344 bytes: {'OK' if good else 'FAIL'}")
    db = load_car_db()
    good = db.get("3773") == "2023 Honda Civic Type R"
    ok &= good
    print(f"car list: {len(db)} cars, ID 3773 = {db.get('3773')}  {'OK' if good else 'FAIL'}")
    good = migrate_bests({"x": {"times": {"1/4 Meile": 9.0}, "traps": {}}})["x"]["times"].get("1/4mi") == 9.0
    ok &= good
    print(f"migration of old best times: {'OK' if good else 'FAIL'}")
    print("SELF-TEST", "PASSED" if ok else "FAILED")
    return 0 if ok else 1


# --------------------------------------------------------------------------- Main

def main():
    if "--selftest" in sys.argv:
        sys.exit(selftest())

    setup_logging()
    if not single_instance():
        print("[Info] already running - asked the running instance to show itself")
        return
    print(f"[Info] data folder: {DATA_DIR}")
    migrate_legacy_files()
    cfg = load_config()
    cars = load_json(CARS_FILE, {})
    if not CARS_FILE.exists():
        cars = {"9999": "Demo car (simulation)"}
        save_json(CARS_FILE, cars)
    car_db = load_car_db()
    print(f"[Info] car list: {len(car_db)} cars loaded, {len(cars)} own names")

    spd = cfg["units"]["speed"]
    engine = DragEngine(cfg[f"speed_intervals_{spd}"], cfg["distances"], BESTS_FILE, cars, car_db, spd)
    udp = UdpListener(engine, DashDetector(cfg.get("dash_offset")))
    udp.start(int(cfg["udp_port"]))
    hk_queue = queue.Queue()
    hotkeys = HotkeyManager(hk_queue)
    hotkeys.set(cfg["hotkeys"])

    stop = threading.Event()
    if "--demo" in sys.argv:
        print("[Info] demo mode: sending simulated telemetry")
        threading.Thread(target=demo_thread, args=(int(cfg["udp_port"]), stop), daemon=True).start()

    threading.Thread(target=watch_show_requests, args=(hk_queue,), daemon=True).start()

    from overlay_ui import Overlay
    from win_tray import TrayIcon
    overlay = Overlay(engine, cfg, hk_queue, hotkeys, udp)
    overlay.root.after(400, overlay.update_hint)
    tray = TrayIcon(hk_queue, ICON_FILE, f"{APP_NAME} {VERSION}", cfg.get("language", "en"))
    tray.start()
    try:
        overlay.run()
    except KeyboardInterrupt:
        pass
    tray.stop()
    stop.set()
    udp.stop()


if __name__ == "__main__":
    main()
