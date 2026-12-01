"""Creates screenshots and animated GIFs for the Nexus page from demo data (needs Pillow).
Run:  .build-venv\\Scripts\\python.exe tools\\make_media.py
Output: nexus\\media\\*.png / *.gif
"""
import copy
import queue
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import fh_drag_overlay as core  # noqa: E402
import overlay_ui as ui  # noqa: E402
from PIL import Image, ImageGrab  # noqa: E402

OUT = ROOT / "nexus" / "media"
OUT.mkdir(parents=True, exist_ok=True)
PORT = 5398

cfg = copy.deepcopy(core.DEFAULT_CONFIG)
cfg.update(udp_port=PORT, window_x=30, window_y=30, alpha=1.0)
core.save_json = ui.save_json = lambda *a, **k: None   # never touch real files
spd = cfg["units"]["speed"]
eng = core.DragEngine(cfg[f"speed_intervals_{spd}"], cfg["distances"], None,
                      {"9999": "Demo car (simulated data)"}, {}, spd)
udp = core.UdpListener(eng, core.DashDetector())
udp.start(PORT)
stop = threading.Event()
ov = ui.Overlay(eng, cfg, queue.Queue(), None, udp)
frames = {"full": [], "compact": []}
recording = {"on": None}


def box(w):
    w.update()
    return (w.winfo_rootx(), w.winfo_rooty(), w.winfo_rootx() + w.winfo_width(), w.winfo_rooty() + w.winfo_height())


def shot(w, name):
    ImageGrab.grab(box(w), all_screens=True).save(OUT / name)


def record():
    if recording["on"]:
        img = ImageGrab.grab(box(ov.root), all_screens=True)
        frames[recording["on"]].append(img.resize((img.width * 6 // 10, img.height * 6 // 10), Image.LANCZOS))
    ov.root.after(125, record)


def save_gif(name, imgs):
    if not imgs:
        return
    pal = [im.convert("P", palette=Image.ADAPTIVE, colors=128) for im in imgs]
    pal[0].save(OUT / name, save_all=True, append_images=pal[1:], duration=125, loop=0, optimize=True)


def start_demo():
    threading.Thread(target=core.demo_thread, args=(PORT, stop), daemon=True).start()


def set_compact(on):
    if bool(cfg.get("compact")) != on:
        ov.toggle_compact()


def settings_shots():
    ov.open_settings()
    sw = ov.settings_win
    for i, p in enumerate(["general", "display", "units", "measure", "sound", "keys"]):
        ov.root.after(500 + i * 600, lambda p=p: sw.show_page(p))
        ov.root.after(800 + i * 600, lambda p=p: shot(sw.win, f"settings_{p}.png"))
    ov.root.after(500 + 6 * 600, sw.cancel)


# timeline (ms): demo run 1 (full view, recorded) -> stills -> run 2 in compact mode (recorded) -> settings
T = ov.root.after
T(300, start_demo)
T(1500, lambda: recording.update(on="full"))
T(26500, lambda: recording.update(on=None))
T(27000, lambda: shot(ov.root, "overlay_full.png"))
T(27500, lambda: set_compact(True))
T(28500, lambda: shot(ov.root, "overlay_compact.png"))
T(28600, lambda: recording.update(on="compact"))     # demo loops: next run starts after braking + stop
T(56000, lambda: recording.update(on=None))
T(56500, lambda: set_compact(False))
T(57500, settings_shots)
T(62500, lambda: (save_gif("demo_full.gif", frames["full"]), save_gif("demo_compact.gif", frames["compact"])))
T(66000, ov.quit)
T(100, record)
ov.run()
stop.set()
for f in sorted(OUT.iterdir()):
    print(f"{f.stat().st_size / 1024:8.0f} KB  {f.name}")
