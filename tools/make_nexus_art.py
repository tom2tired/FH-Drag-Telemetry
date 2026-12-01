"""Builds the Nexus header banner (1300x372) and 16:9 gallery images (1920x1080) from nexus/media screenshots."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
MEDIA = ROOT / "nexus" / "media"
OUT = ROOT / "nexus" / "upload"
OUT.mkdir(parents=True, exist_ok=True)
FONTS = Path("C:/Windows/Fonts")

BG1, BG2 = (11, 13, 18), (22, 27, 36)
ORANGE, FG, DIM, GREEN = (255, 107, 26), (232, 235, 240), (140, 148, 162), (61, 220, 132)


def font(size, bold=False):
    for name in (["seguisb.ttf", "segoeuib.ttf"] if bold else ["segoeui.ttf"]):
        p = FONTS / name
        if p.exists():
            return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


def background(w, h):
    img = Image.new("RGB", (w, h), BG1)
    d = ImageDraw.Draw(img)
    for y in range(h):                       # vertical gradient
        t = y / h
        d.line([(0, y), (w, y)], fill=tuple(int(BG2[i] * (1 - t) + BG1[i] * t) for i in range(3)))
    glow = Image.new("RGB", (w, h), (0, 0, 0))   # soft orange glow bottom right
    ImageDraw.Draw(glow).ellipse([w * 0.55, h * 0.35, w * 1.25, h * 1.5], fill=(90, 34, 6))
    img = Image.blend(img, glow.filter(ImageFilter.GaussianBlur(h // 4)), 0.35)
    d = ImageDraw.Draw(img)
    cs = max(10, h // 36)                     # checkered finish-line strip at the bottom
    for row in range(2):
        for col in range(w // cs + 1):
            if (row + col) % 2 == 0:
                d.rectangle([col * cs, h - (2 - row) * cs, col * cs + cs - 1, h - (1 - row) * cs - 1],
                            fill=(30, 35, 44))
    return img


def paste_shot(canvas, shot_path, box, shadow=True):
    """Fits a screenshot into box=(x, y, w, h), keeps aspect ratio, adds a shadow and thin border."""
    shot = Image.open(shot_path).convert("RGB")
    x, y, bw, bh = box
    s = min(bw / shot.width, bh / shot.height)
    shot = shot.resize((int(shot.width * s), int(shot.height * s)), Image.LANCZOS)
    px, py = x + (bw - shot.width) // 2, y + (bh - shot.height) // 2
    if shadow:
        sh = Image.new("L", canvas.size, 0)
        ImageDraw.Draw(sh).rectangle([px + 10, py + 14, px + shot.width + 10, py + shot.height + 14], fill=170)
        canvas.paste((0, 0, 0), (0, 0), sh.filter(ImageFilter.GaussianBlur(18)))
    canvas.paste(shot, (px, py))
    ImageDraw.Draw(canvas).rectangle([px - 1, py - 1, px + shot.width, py + shot.height], outline=(45, 52, 64))
    return px, py, shot.width, shot.height


def text_block(d, x, y, title, lines, title_size=64, line_size=30, width=None):
    d.rectangle([x, y + 10, x + 7, y + title_size + 4], fill=ORANGE)
    d.text((x + 26, y), title, font=font(title_size, True), fill=FG)
    y += title_size + 34
    for ln in lines:
        if ln.startswith("•"):
            d.text((x + 26, y), "•", font=font(line_size, True), fill=ORANGE)
            d.text((x + 56, y), ln[1:].strip(), font=font(line_size), fill=FG)
        else:
            d.text((x + 26, y), ln, font=font(line_size), fill=DIM)
        y += int(line_size * 1.65)
    return y


def footer(d, w, h):
    d.text((60, h - 92), "FH Drag Telemetry", font=font(26, True), fill=ORANGE)
    d.text((310, h - 92), "Reads the official Data Out telemetry only  ·  the game is not modified",
           font=font(22), fill=DIM)


# ---------------------------------------------------------------- header 1300x372
W, H = 1300, 372
img = background(W, H)
d = ImageDraw.Draw(img)
icon = Image.open(ROOT / "assets" / "app_512.png").convert("RGBA").resize((150, 150), Image.LANCZOS)
img.paste(icon, (60, 92), icon)
d.text((240, 92), "FH Drag Telemetry", font=font(68, True), fill=FG)
d.text((244, 182), "Drag racing timer overlay for Forza Horizon 6", font=font(30), fill=ORANGE)
d.text((244, 232), "0-100  ·  1/4 mile  ·  trap speeds  ·  best times per car", font=font(24), fill=DIM)
shot = Image.open(MEDIA / "overlay_compact.png").convert("RGB")
s = 330 / shot.height
shot = shot.resize((int(shot.width * s), 330), Image.LANCZOS)
img.paste(shot, (W - shot.width - 50, 21))
d.rectangle([W - shot.width - 51, 20, W - 50, 351], outline=(45, 52, 64))
img.save(OUT / "header_1300x372.png")

# ---------------------------------------------------------------- gallery 1920x1080
W, H = 1920, 1080
slides = [
    ("1_overview.png", "overlay_full.png", "Every run, timed automatically",
     ["Stop, wait for READY, launch - that's it.", "",
      "• 0-100, 0-200, 100-200, 200-300 km/h", "• 60 ft, 1/8 mile, 1/4 mile, 1/2 mile, 1 mile",
      "• Trap speeds at every distance", "• Best times saved per car and tune",
      "• Live RPM, power, torque, boost, G-force"]),
    ("2_compact.png", "overlay_compact.png", "Compact mode",
     ["One click on the button in the bottom right.", "",
      "• Car, speed, gear and RPM", "• 0-100, 1/8 and 1/4 mile", "• Trap speed and personal best",
      "", "Everything else stays out of the way."]),
    ("3_units.png", "settings_units.png", "Your units, your language",
     ["Works the way you're used to.", "",
      "• km/h or mph", "• hp, PS or kW", "• Nm or lb-ft", "• bar, psi or kPa", "• English and German"]),
    ("4_measure.png", "settings_measure.png", "Measure what you want",
     ["Pick your own speed intervals and distances.", "",
      "• 0-60, 60-130, 100-200 ... any interval",
      "• Rolling intervals work without stopping", "• Metric distances like 100 m and 400 m too"]),
    ("5_hotkeys.png", "settings_keys.png", "Stays out of your way",
     ["Global hotkeys that work in-game.", "",
      "• O  - show / hide", "• Shift+O  - reset run", "• Ctrl+Shift+O  - reset everything (press twice)",
      "• Ctrl+O  - settings", "• Tray icon, click-through mode, optional sounds"]),
]
for name, shot_name, title, lines in slides:
    img = background(W, H)
    d = ImageDraw.Draw(img)
    text_block(d, 90, 250, title, lines)
    paste_shot(img, MEDIA / shot_name, (1000, 70, 860, 900))
    footer(d, W, H)
    img.save(OUT / f"gallery_{name}")

for f in sorted(OUT.iterdir()):
    print(f"{f.stat().st_size / 1024:6.0f} KB  {f.name}")
