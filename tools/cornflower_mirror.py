"""Page 2 cornflower (Ana, Dec 2026): the long-stem cornflower mirrored (it now leans the other way),
with one long extra petal on the side facing the dancing photo, so that a petal is what enters the picture.
Makes cornflower-p2.webp (night) and day/cornflower-p2.webp (day) from cornflower-long.webp;
then run tools/make_phone_art.py for the phone copies.

  python3 tools/cornflower_mirror.py
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
PIVOT = (500, 470)   # where the petals meet the green cup, in the mirrored 1031 x 2156 picture
STRETCH = 1.55       # how much longer the new petal is than the petals it is copied from
ANGLE = 4            # its tilt below the horizontal-ish right-hand petals, in degrees
PAD = 700            # room on the right for the new petal

for folder in ["assets/img", "assets/img/day"]:
    c = Image.open(ROOT / folder / "cornflower-long.webp").convert("RGBA").transpose(Image.FLIP_LEFT_RIGHT)
    W, H = c.size
    # one petal: the long lower right-hand petal, cut out with a soft inner edge (hidden behind the head)
    m = Image.new("L", c.size, 0)
    ImageDraw.Draw(m).polygon([(560, 480), (760, 440), (1031, 425), (1031, 570), (820, 620), (620, 565)], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(9))
    petal = c.copy()
    petal.putalpha(Image.composite(c.getchannel("A"), Image.new("L", c.size, 0), m))
    petal = petal.crop((PIVOT[0], 0, W, 700))                       # from the cup outwards
    petal = petal.resize((round(petal.width * STRETCH), round(petal.height * 1.08)), Image.LANCZOS)
    # give it a petal's outline: an oval that narrows towards the tip, so no straight cut shows
    x0, y0, x1, y1 = petal.getbbox(); w, h = x1 - x0, y1 - y0
    oval = Image.new("L", petal.size, 0)
    ImageDraw.Draw(oval).ellipse((x0 - .7 * w, y0 + .02 * h, x1 + .04 * w, y1 + .12 * h), fill=255)
    oval = oval.filter(ImageFilter.GaussianBlur(4))
    petal.putalpha(Image.composite(petal.getchannel("A"), Image.new("L", petal.size, 0), oval))
    big = Image.new("RGBA", (W + PAD, H), (0, 0, 0, 0))
    big.alpha_composite(petal, (PIVOT[0] - 30, -round(PIVOT[1] * .08)))
    big = big.rotate(-ANGLE, resample=Image.BICUBIC, center=PIVOT)
    big.putalpha(big.getchannel("A").point(lambda v: 0 if v < 150 else v))   # no faint smear where the cut was softened
    out = Image.new("RGBA", (W + PAD, H), (0, 0, 0, 0))
    out.alpha_composite(big)
    out.alpha_composite(c)                                          # the flower itself on top: the petal grows from behind the head
    out = out.crop(out.getbbox())
    dst = ROOT / folder / "cornflower-p2.webp"
    out.save(dst, "WEBP", quality=90, method=6, alpha_quality=95)
    print(dst.relative_to(ROOT), out.size, dst.stat().st_size // 1024, "KB")
