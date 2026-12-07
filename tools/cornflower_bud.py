"""Page 2 cornflower (Ana, 7 Dec 2026): the long-stem cornflower mirrored back (leaf toward the photo)
with a cornflower BUD on its own thin stem, branching from the main stem and reaching into the dancing photo.
The bud and its stem are the real stitches of the bud in "Trittico botanico ricamato su lino" (cut out with
the same matte as every other embroidery, then mirrored and enlarged); nothing is drawn.
Makes cornflower-p2.webp (night) and day/cornflower-p2.webp (day); then run tools/make_phone_art.py.

  python3 tools/cornflower_bud.py /path/to/visual_references
"""
import math, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from clean_cutouts import SRC, OUT, matte, keep_big

CROP = (560, 330, 980, 820)                     # the bud's corner of the triptych
OUTLINE = [(85, 62), (160, 62), (168, 150), (212, 262), (192, 266), (140, 160), (82, 132)]   # bud + its stem, inside CROP
BASE = (202, 262)                                # where that piece of stem is cut, inside CROP
SCALE = 5.0                                      # bud about a third as wide as the flower head
LEAN = 16                                        # extra lean toward the photo, degrees
JOIN = (548, 1336)                               # where the bud's stem meets the main stem, in cornflower-long

for night in (True, False):
    strict = dict(t0=12, t1=28, w_light=0.25, erode=1.0) if night else dict(w_light=0.5)
    piece = keep_big(matte(Image.open(SRC / "Trittico botanico ricamato su lino.png").crop(CROP), **strict), 40)
    m = Image.new("L", piece.size, 0); ImageDraw.Draw(m).polygon(OUTLINE, fill=255)
    m = m.filter(ImageFilter.GaussianBlur(1.5))
    a = np.minimum(np.asarray(piece)[..., 3], np.asarray(m))
    # the cut end of the stem fades out over a few pixels; it sits under the main stem
    yy = np.arange(piece.height)[:, None] * np.ones((1, piece.width))
    a = (a * np.clip((BASE[1] - yy) / 4, 0, 1)).astype("uint8")
    piece.putalpha(Image.fromarray(a))
    piece = piece.transpose(Image.FLIP_LEFT_RIGHT)
    bx, by = piece.width - 1 - BASE[0], BASE[1] - 2
    piece = piece.resize((round(piece.width * SCALE), round(piece.height * SCALE)), Image.LANCZOS)
    bx, by = bx * SCALE, by * SCALE
    cx, cy = piece.width / 2, piece.height / 2
    rot = piece.rotate(-LEAN, resample=Image.BICUBIC, expand=True)
    t = math.radians(LEAN)
    # where the base lands after the clockwise turn
    dx, dy = bx - cx, by - cy
    rbx = dx * math.cos(t) - dy * math.sin(t) + rot.width / 2
    rby = dx * math.sin(t) + dy * math.cos(t) + rot.height / 2
    flower = Image.open(OUT / ("" if night else "day") / "cornflower-long.webp").convert("RGBA")
    ox, oy = round(JOIN[0] - rbx), round(JOIN[1] - rby)
    L, T = min(0, ox), min(0, oy)
    canvas = Image.new("RGBA", (max(flower.width, ox + rot.width) - L, max(flower.height, oy + rot.height) - T), (0, 0, 0, 0))
    canvas.alpha_composite(rot, (ox - L, oy - T))
    canvas.alpha_composite(flower, (-L, -T))          # the main stem on top hides the cut
    out = canvas.crop(canvas.getbbox())
    dst = OUT / ("" if night else "day") / "cornflower-p2.webp"
    out.save(dst, "WEBP", quality=92, method=6, alpha_quality=95)
    print(dst.name, "night" if night else "day", out.size, "flower at", -L - canvas.getbbox()[0], -T - canvas.getbbox()[1])
