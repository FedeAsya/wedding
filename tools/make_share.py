"""Link preview picture (WhatsApp, Telegram, iMessage...): the couple sticker on cream paper, 1200x630.

  python3 tools/make_share.py
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
im = Image.open(ROOT / "tools" / "from_pdf" / "sticker.png").convert("RGB")
w, h = im.size
work = im.copy()
for seed in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1), (w // 2, 0)]:
    ImageDraw.floodfill(work, seed, (255, 0, 255), thresh=18)        # the plain background, from the edges inwards
m = np.all(np.asarray(work) == (255, 0, 255), axis=2)
alpha = Image.fromarray(np.where(m, 0, 255).astype("uint8")).filter(ImageFilter.GaussianBlur(0.8))
logo = im.convert("RGBA"); logo.putalpha(alpha)
a = np.asarray(alpha) > 60
rows = np.nonzero(a.sum(1) > 0.04 * w)[0]; cols = np.nonzero(a.sum(0) > 0.04 * h)[0]
logo = logo.crop((cols[0] - 6, rows[0] - 6, cols[-1] + 7, rows[-1] + 7))

W, H = 1200, 630
paper = Image.open(ROOT / "assets" / "img" / "cream-paper.jpg").convert("RGB")
card = Image.new("RGB", (W, H))
for x in range(0, W, paper.width):
    for y in range(0, H, paper.height):
        card.paste(paper, (x, y))
s = 520 / logo.height
logo = logo.resize((round(logo.width * s), round(logo.height * s)), Image.LANCZOS)
card.paste(logo, ((W - logo.width) // 2, (H - logo.height) // 2), logo)
card.save(ROOT / "assets" / "img" / "share.jpg", quality=86, optimize=True)
print("share.jpg", card.size)
