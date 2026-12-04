"""Site icon (browser tab, phone home screen) from the couple sticker: cut out, cropped tight so it fills the icon.

  python3 tools/make_icon.py
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
im = Image.open(ROOT / "tools" / "from_pdf" / "sticker.png").convert("RGB")
w, h = im.size
work = im.copy()
for seed in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1), (w // 2, 0)]:
    ImageDraw.floodfill(work, seed, (255, 0, 255), thresh=18)       # the plain background, from the edges inwards
alpha = Image.eval(work.convert("RGB").split()[1], lambda v: 0)     # start empty
px = work.load(); a = alpha.load()
for y in range(h):
    for x in range(w):
        a[x, y] = 0 if px[x, y] == (255, 0, 255) else 255
alpha = alpha.filter(ImageFilter.GaussianBlur(0.8))
logo = im.convert("RGBA"); logo.putalpha(alpha)
import numpy as np
m = np.asarray(alpha) > 60
rows = np.nonzero(m.sum(1) > 0.04 * w)[0]; cols = np.nonzero(m.sum(0) > 0.04 * h)[0]   # ignore stray specks
box = (max(0, cols[0] - 6), max(0, rows[0] - 6), min(w, cols[-1] + 7), min(h, rows[-1] + 7))
arr = np.asarray(logo).copy(); keep = np.zeros_like(m); keep[box[1]:box[3], box[0]:box[2]] = True
arr[..., 3] = np.where(keep, arr[..., 3], 0); logo = Image.fromarray(arr, "RGBA").crop(box)
side = max(logo.size)
sq = Image.new("RGBA", (side, side), (0, 0, 0, 0))
sq.paste(logo, ((side - logo.width) // 2, side - logo.height), logo)   # stands on the bottom edge
for size, name in [(96, "favicon.png"), (180, "apple-touch-icon.png")]:
    sq.resize((size, size), Image.LANCZOS).save(ROOT / "assets" / "img" / name)
    print(name, size)
