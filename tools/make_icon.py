"""Builds assets/app.ico (all Windows sizes) and assets/app_512.png from assets/icon_source.(png|webp).
The black area outside the rounded tile is made transparent. Needs Pillow (build time only)."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
src = next((p for p in (OUT / "icon_source.png", OUT / "icon_source.webp") if p.exists()), None)
if src is None:
    raise SystemExit("assets/icon_source.png not found")

img = Image.open(src).convert("RGB")
w, h = img.size

# Flood-fill the outer black from all four corners. The light rounded border stops the fill,
# so the black inside the tile stays untouched.
MARK = (255, 0, 255)
work = img.copy()
for seed in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
    if work.getpixel(seed) != MARK:
        ImageDraw.floodfill(work, seed, MARK, thresh=60)

outside = Image.new("L", (w, h), 0)
pixels = work.get_flattened_data() if hasattr(work, "get_flattened_data") else work.getdata()
outside.putdata([255 if tuple(p) == MARK else 0 for p in pixels])
# soften the edge so the transparent corners are anti-aliased
alpha = Image.eval(outside.filter(ImageFilter.GaussianBlur(1.2)), lambda v: 255 - v)

rgba = img.convert("RGBA")
rgba.putalpha(alpha)
bbox = alpha.point(lambda v: 255 if v > 8 else 0).getbbox()
rgba = rgba.crop(bbox)

# square canvas with a small margin
side = int(max(rgba.size) * 1.04)
canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
canvas.paste(rgba, ((side - rgba.width) // 2, (side - rgba.height) // 2), rgba)
canvas = canvas.resize((1024, 1024), Image.LANCZOS)

canvas.resize((512, 512), Image.LANCZOS).save(OUT / "app_512.png")
canvas.save(OUT / "app.ico", sizes=[(16, 16), (20, 20), (24, 24), (32, 32), (40, 40), (48, 48), (64, 64),
                                   (128, 128), (256, 256)])
print("icon written from", src.name)
