"""Smaller copies of the embroideries for phones (assets/img/m/ and assets/img/day/m/).
Sized for the largest phone (430 px wide) at 3x pixel density, so they stay sharp.
Rerun after tools/clean_cutouts.py or bouquet_stems.py change an embroidery.

  python3 tools/make_phone_art.py
"""
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SIZES = {   # name: (max width, max height) on a phone, in image pixels
    "emb-range.webp": (1500, None),
    "tree-mid.webp": (None, 1900),
    "tree-left.webp": (None, 1150),
    "cornflower-long.webp": (None, 800),
    "cornflower-p2.webp": (None, 800),
    "emb-botanical.webp": (1200, None),
    "emb-stems.webp": (1200, None),
}
for folder in ["assets/img", "assets/img/day"]:
    (ROOT / folder / "m").mkdir(exist_ok=True)
    for name, (mw, mh) in SIZES.items():
        im = Image.open(ROOT / folder / name)
        s = min(mw / im.width if mw else 1, mh / im.height if mh else 1, 1)
        im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
        out = ROOT / folder / "m" / name
        im.save(out, "WEBP", quality=85, method=6, alpha_quality=90)
        print(out.relative_to(ROOT), im.size, out.stat().st_size // 1024, "KB")
