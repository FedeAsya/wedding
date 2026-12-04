"""Prepare web-sized images for the wedding site from the original files.

Run from the `site` folder:   python3 tools/prepare_images.py
Needs Pillow (pip install pillow). Originals are only read, never changed.
To add a new photo later, just drop a resized .jpg into assets/img/ and
reference it in content.js; this script is only for the first conversion.
"""
import math
import random
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT.parent / "visual_references"
EXTRA = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "tools" / "from_pdf"
OUT = ROOT / "assets" / "img"
OUT.mkdir(parents=True, exist_ok=True)
SEL = SRC / "selected"


def fit(im, long_side):
    im = im.copy()
    im.thumbnail((long_side, long_side), Image.LANCZOS)
    return im


def save_jpg(im, name, long_side=1400, q=82):
    fit(im.convert("RGB"), long_side).save(OUT / name, quality=q, optimize=True, progressive=True)


PAPER = "night"   # which paper the embroidery is sewn into: "night" (navy) or "day" (cream)
HI = 2   # embroideries are worked at twice the source size, so stitches stay crisp on sharp screens


def save_webp(im, name, long_side=1600, q=84):
    dest = OUT if PAPER == "night" else OUT / "day"
    dest.mkdir(exist_ok=True)
    fit(im, long_side * HI).save(dest / name, quality=q, method=6)


def strip_white_frame(im, tol=20):
    """Remove the thin white border so CSS can draw one consistent frame."""
    rgb = im.convert("RGB")
    diff = ImageChops.difference(rgb, Image.new("RGB", rgb.size, (255, 255, 255)))
    box = diff.convert("L").point(lambda v: 255 if v > tol else 0).getbbox()
    return rgb.crop(box) if box else rgb


def white_to_alpha(im, lo=215, hi=238):
    """Fade near-white background to transparent (for the mountain cut-out)."""
    rgb = im.convert("RGB")
    lum = rgb.convert("L")
    # minimum channel catches coloured threads that are bright in one channel only
    mn = ImageChops.darker(ImageChops.darker(*rgb.split()[:2]), rgb.split()[2])
    alpha = mn.point(lambda v: 255 if v < lo else (0 if v > hi else int(255 * (hi - v) / (hi - lo))))
    alpha = alpha.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.6))
    import numpy as np
    c = np.asarray(rgb).astype(float); al = np.asarray(alpha).astype(float)[..., None] / 255
    f = np.where(al > 0.98, c, (c - (1 - al) * 255) / np.maximum(al, 0.25))
    out = Image.fromarray(np.clip(f, 0, 255).astype("uint8"), "RGB").convert("RGBA")
    out.putalpha(alpha)
    return out   # not cropped


def linen_to_alpha(im, near=60, far=110, bright_keep=False, fill_holes=False, solid_red=False, petal_zone=0.085, texture_petals=False, peel_boxes=(), petal_box=None):
    """Cut embroidery off its linen cloth so it sits straight on the navy.
    Pixels close to the cloth colour fade out; small holes inside the stitching
    (light highlights) are kept; white threads are kept with bright_keep."""
    import numpy as np
    rgb = im.convert("RGB")
    small = rgb.resize((64, 64))
    corners = [small.getpixel(p) for p in [(1, 1), (62, 1), (1, 62), (62, 62)]]
    bg = tuple(sorted(c[k] for c in corners)[2] for k in range(3))
    diff = ImageChops.difference(rgb, Image.new("RGB", rgb.size, bg))
    r, g, b = diff.split()
    dist = ImageChops.add(ImageChops.add(r, g), b)
    if bright_keep:   # white thread is neutral; the cream cloth is warm (red > blue)
        R, G, B = [np.asarray(ch).astype(float) for ch in rgb.split()]
        warmth = np.asarray(Image.fromarray(np.clip(R - B + 64, 0, 255).astype("uint8")).filter(ImageFilter.BoxBlur(1))).astype(float) - 64
        bg_warm = bg[0] - bg[2]
        white = np.clip((bg_warm - 5 - warmth) / 5, 0, 1) * 255
        white_a = Image.fromarray(white.astype("uint8")).filter(ImageFilter.MedianFilter(3)).filter(ImageFilter.MaxFilter(3))
        # chamomile: the petals round every yellow centre are filled in solid, so
        # each flower is a whole white daisy instead of a few loose white stitches
        yellow = (R > 190) & (G > 150) & (R - B > 105) & (R - G < 75)      # daisy centres, not orange or red thread
        if yellow.sum() > 200:
            k = int(rgb.width * petal_zone) * 2 + 1
            zone = np.asarray(Image.fromarray((yellow * 255).astype("uint8")).filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.MaxFilter(k))) > 0
            lum = (R + G + B) / 3
            shade = (sum(bg) / 3 - lum > 14) & (lum > 120) & (R - B < 70)      # grooves and shadows between petals
            loose = ((warmth < bg_warm - 4) | shade) & zone & ~yellow
            pm = Image.fromarray((loose * 255).astype("uint8")).filter(ImageFilter.MedianFilter(5))
            pm = pm.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.MinFilter(7))
            pm = pm.filter(ImageFilter.GaussianBlur(2.5)).point(lambda v: 255 if v > 120 else 0).filter(ImageFilter.GaussianBlur(1))
            if petal_box:   # the daisies live in this part of the picture only
                pb = np.zeros_like(zone); x0, y0, x1, y1 = petal_box
                pb[int(y0 * rgb.height):int(y1 * rgb.height), int(x0 * rgb.width):int(x1 * rgb.width)] = True
                zone = zone & pb
            if texture_petals:
                # ivory petals have almost the colour of the cloth, so colour alone tears them.
                # Stitches are busier than the plain weave: use that texture to keep each daisy whole.
                L = rgb.convert("L"); l_ = np.asarray(L).astype(float)
                hp = np.abs(l_ - np.asarray(L.filter(ImageFilter.GaussianBlur(1.2))).astype(float))
                tx = np.asarray(Image.fromarray(np.clip(hp * 20, 0, 255).astype("uint8")).filter(ImageFilter.GaussianBlur(2.5))).astype(float)
                ref = tx[5:200, 5:200]
                zone = np.asarray(Image.fromarray((zone * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(k / 6))) > 128   # round, not square
                gb = np.asarray(rgb.filter(ImageFilter.GaussianBlur(1.5))).astype(float)
                gw = gb[..., 0] - gb[..., 2]; gl = gb.mean(-1)
                m_ = ((tx > ref.mean() + 3 * ref.std()) | (gw < np.median(gw[5:200, 5:200]) - 5) | (np.median(gl[5:200, 5:200]) - gl > 10)) & zone
                pm = Image.fromarray((m_ * 255).astype("uint8")).filter(ImageFilter.MedianFilter(5))
                pm = pm.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.MinFilter(9))
                pm = pm.filter(ImageFilter.GaussianBlur(1.6)).point(lambda v: 255 if v > 135 else 0).filter(ImageFilter.GaussianBlur(0.8))
                white_a = pm   # no loose white specks outside the daisies
            else:
                white_a = ImageChops.lighter(white_a, pm)
    alpha = dist.point(lambda v: 0 if v < near else (255 if v > far else int(255 * (v - near) / (far - near))))
    alpha = alpha.filter(ImageFilter.MedianFilter(5))
    if fill_holes:
        solid = alpha.point(lambda v: 255 if v > 60 else 0)
        solid = solid.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5))   # close tiny gaps
        work = solid.convert("RGB")
        ImageDraw.floodfill(work, (0, 0), (255, 0, 0), thresh=10)
        outside = work.split()[1].point(lambda v: 255 if v == 0 else 0)          # flooded = outside
        holes = ImageChops.subtract(ImageChops.invert(outside), solid)
        alpha = ImageChops.lighter(alpha, holes)
        alpha = ImageChops.lighter(alpha, ImageChops.multiply(solid, alpha.point(lambda v: 255)))
        alpha = ImageChops.darker(ImageChops.lighter(alpha, solid.filter(ImageFilter.MinFilter(3))), ImageChops.invert(outside).filter(ImageFilter.MaxFilter(3)))
    alpha = alpha.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.8))
    if bright_keep:
        alpha = ImageChops.lighter(alpha, white_a)
    red_solid = None
    if solid_red:   # poppy and pomegranate: pale pink thread is close to the cloth colour and
        # would be cut out, leaving holes. Everything inside the red outline stays whole.
        R_, G_, B_ = [np.asarray(ch).astype(int) for ch in rgb.split()]
        red = (R_ > 150) & (R_ - B_ > 50) & (R_ - G_ > 35)
        m = Image.fromarray((red * 255).astype("uint8")).filter(ImageFilter.MedianFilter(5))
        k = int(rgb.width * 0.012) * 2 + 1
        m = m.filter(ImageFilter.MaxFilter(k)).filter(ImageFilter.MinFilter(k))
        work = m.convert("RGB"); ImageDraw.floodfill(work, (0, 0), (255, 0, 0), thresh=10)
        inside = work.split()[0].point(lambda v: 255 if v == 0 else 0)      # black pixels the flood did not reach
        red_solid = ImageChops.lighter(m, inside).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(1))
        if peel_boxes:   # bare cloth caught between the points of the pomegranate crown: let it go
            cloth = dist.point(lambda v: 255 if v < near else 0).filter(ImageFilter.MedianFilter(3))
            wk = cloth.convert("RGB"); ImageDraw.floodfill(wk, (0, 0), (255, 0, 0), thresh=10)
            reach = wk.split()[1].point(lambda v: 255 if v == 0 else 0).filter(ImageFilter.MaxFilter(3))
            box = Image.new("L", rgb.size, 0); bd = ImageDraw.Draw(box)
            for x0, y0, x1, y1 in peel_boxes:
                bd.rectangle([int(x0 * rgb.width), int(y0 * rgb.height), int(x1 * rgb.width), int(y1 * rgb.height)], fill=255)
            red_solid = ImageChops.subtract(red_solid, ImageChops.darker(reach, box).filter(ImageFilter.GaussianBlur(0.8)))
        alpha = ImageChops.lighter(alpha, red_solid)
    # un-mix the cloth colour out of the soft edge so no cream halo is left
    c = np.asarray(rgb).astype(float); al = np.asarray(alpha).astype(float)[..., None] / 255
    bgv = np.array(bg, float)
    f = (c - (1 - al) * bgv) / np.maximum(al, 0.25)
    f = np.where(al > 0.98, c, f)
    if bright_keep:   # white petals keep their own (bright) colour and are opaque
        wa = np.asarray(white_a).astype(float)[..., None] / 255
        f = f * (1 - wa) + np.minimum(c * 1.05 + 4, 255) * wa
        alpha = ImageChops.lighter(alpha, white_a.point(lambda v: min(255, v * 2)))
    if red_solid is not None:
        rs = np.asarray(red_solid).astype(float)[..., None] / 255
        f = f * (1 - rs) + c * rs
    out = Image.fromarray(np.clip(f, 0, 255).astype("uint8"), "RGB").convert("RGBA")
    out.putalpha(alpha)
    return out   # not cropped: keeps the same frame as in the PDF layout


def drop_linen(im, lum_min=150, sat_max=55):
    """Take out what is left of the pale cloth between and around the threads
    (it shows as a white halo and white specks once the piece sits on navy)."""
    import numpy as np
    a = np.asarray(im.convert("RGBA")).astype(int)
    R, G, B = a[..., 0], a[..., 1], a[..., 2]
    mx = np.maximum(np.maximum(R, G), B); mn = np.minimum(np.minimum(R, G), B)
    cloth = ((R + G + B) / 3 > lum_min) & (mx - mn < sat_max) & (B <= np.maximum(R, G) + 6)   # pale and not blue thread
    m = Image.fromarray((cloth * 255).astype("uint8")).filter(ImageFilter.MedianFilter(3)).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(0.7))
    out = im.convert("RGBA").copy()
    out.putalpha(ImageChops.subtract(out.getchannel("A"), m))
    return out


def weave(w, h, seed=1, strength=0.10):
    """A linen-like weave: random thread-thickness per row and per column."""
    import numpy as np
    rng = np.random.default_rng(seed)
    rows = rng.normal(0, 1, (h, 1)); cols = rng.normal(0, 1, (1, w))
    fine = rng.normal(0, 1, (h, w))
    t = 0.45 * rows + 0.45 * cols + 0.35 * fine
    t = (t - t.mean()) / t.std()
    return 1 + strength * t


def sew(im, seed=1):
    """Make an embroidery cut-out look stitched THROUGH the navy paper:
    the outline breaks up into separate thread ends (no smooth cut edge),
    the thread sinks into the paper at its ends, and needle holes are
    punched just outside the stitches."""
    import numpy as np
    rng = np.random.default_rng(seed)
    rgba = im.convert("RGBA")
    # work at double size: finer stitch ends and needle holes, sharper thread
    rgba = rgba.resize((rgba.width * HI, rgba.height * HI), Image.LANCZOS)
    w, h = rgba.size
    a = rgba.split()[3]
    arr = np.asarray(rgba).astype(float)
    # 0. thread relief: every strand gets a lit ridge and a shaded groove,
    #    so the yarn reads as raised, twisted thread rather than a flat print
    lum = Image.fromarray(arr[..., :3].mean(-1).astype("uint8"))
    fine = np.asarray(lum).astype(float) - np.asarray(lum.filter(ImageFilter.GaussianBlur(2.2))).astype(float)
    wide = np.asarray(lum.filter(ImageFilter.GaussianBlur(2.2))).astype(float) - np.asarray(lum.filter(ImageFilter.GaussianBlur(9))).astype(float)
    arr[..., :3] = np.clip(arr[..., :3] + (1.5 * fine + 0.45 * wide)[..., None], 0, 255)
    # 1. frayed stitch ends along the outline: streaky noise in two directions
    def streaks(sx, sy):
        n = rng.random((max(1, h // sy), max(1, w // sx)))
        return np.asarray(Image.fromarray((n * 255).astype("uint8")).resize((w, h), Image.BILINEAR)).astype(float) / 255
    fray = np.maximum(streaks(2, 11), streaks(11, 2))
    band = np.asarray(ImageChops.subtract(a, a.filter(ImageFilter.MinFilter(13)))).astype(float) / 255
    alpha = arr[..., 3] / 255
    alpha = alpha * (1 - band * (fray < 0.55))
    # 2. thread sinks into the paper at the outline (darker ends)
    inner = Image.fromarray((alpha * 255).astype("uint8")).filter(ImageFilter.MinFilter(7))
    edge = np.clip(alpha - np.asarray(inner).astype(float) / 255, 0, 1)
    arr[..., :3] *= (1 - (0.35 if PAPER == "night" else 0.16) * edge)[..., None]
    arr[..., :3] *= (1 + 0.04 * rng.normal(0, 1, (h, w)))[..., None]
    # 3. needle holes: small dark dots a couple of pixels outside the stitches
    A = Image.fromarray((alpha * 255).astype("uint8"))
    ring = np.asarray(ImageChops.subtract(A.filter(ImageFilter.MaxFilter(9)), A.filter(ImageFilter.MaxFilter(5)))).astype(float) / 255
    holes = ring * (rng.random((h, w)) > 0.93)
    holes = np.asarray(Image.fromarray((holes * 255).astype("uint8")).filter(ImageFilter.MaxFilter(5))).astype(float) / 255 * (0.8 if PAPER == "night" else 0.4)
    dark = np.array([6, 12, 24] if PAPER == "night" else [150, 124, 92], float)   # needle holes: shadow in navy / in cream paper
    out_a = alpha + holes * (1 - alpha)
    mix = np.where(out_a > 0, alpha / np.maximum(out_a, 1e-6), 0)[..., None]
    arr[..., :3] = arr[..., :3] * mix + dark * (1 - mix)
    arr[..., 3] = out_a * 255
    return Image.fromarray(np.clip(arr, 0, 255).astype("uint8"), "RGBA")


def largest_part(im):
    """Keep only the biggest connected piece (drops stray leaves)."""
    import numpy as np
    a = np.asarray(im.split()[3].filter(ImageFilter.MinFilter(11))) > 60
    h, w = a.shape
    lab = np.zeros((h, w), int); best, best_n, cur = 0, 0, 0
    for y0 in range(h):
        for x0 in range(w):
            if a[y0, x0] and not lab[y0, x0]:
                cur += 1; stack = [(y0, x0)]; lab[y0, x0] = cur; n = 0
                while stack:
                    y, x = stack.pop(); n += 1
                    for yy, xx in ((y+1, x), (y-1, x), (y, x+1), (y, x-1)):
                        if 0 <= yy < h and 0 <= xx < w and a[yy, xx] and not lab[yy, xx]:
                            lab[yy, xx] = cur; stack.append((yy, xx))
                if n > best_n: best, best_n = cur, n
    keep = Image.fromarray(((lab == best) * 255).astype("uint8")).filter(ImageFilter.MaxFilter(13))
    out = im.copy(); out.putalpha(ImageChops.darker(im.split()[3], keep))
    return out.crop(keep.getbbox())


def navy_paper(size=768, seed=11, base=(19, 35, 61), amp=1.0):
    """Seamless navy paper: soft mottling, fine grain and a few long fibres."""
    import numpy as np
    rng = np.random.default_rng(seed)
    def smooth(scale):
        n = rng.normal(0, 1, (size, size))
        f = np.fft.fft2(n)
        ky = np.fft.fftfreq(size)[:, None]; kx = np.fft.fftfreq(size)[None, :]
        f *= np.exp(-(kx ** 2 + ky ** 2) * (scale ** 2))
        out = np.real(np.fft.ifft2(f)); return (out - out.mean()) / out.std()
    t = 1 + amp * (0.012 * smooth(40) + 0.018 * rng.normal(0, 1, (size, size)))   # nearly flat navy
    base = np.array(base, float)
    img = Image.fromarray(np.clip(base[None, None, :] * t[..., None], 0, 255).astype("uint8"), "RGB")
    d = ImageDraw.Draw(img, "RGBA")
    for _ in range(0):                        # (no light fibres: Ana wants a flat navy) (drawn wrapped so the tile is seamless)
        x, y = rng.uniform(0, size, 2); ang = rng.uniform(0, 6.28); L = rng.uniform(6, 26)
        light = rng.random() > .5
        col = (60, 85, 125, 70) if light else (8, 16, 32, 70)
        for ox in (-size, 0, size):
            for oy in (-size, 0, size):
                pts = [(x + ox + k * L / 4 * math.cos(ang + 0.15 * math.sin(k)), y + oy + k * L / 4 * math.sin(ang + 0.15 * math.sin(k))) for k in range(5)]
                d.line(pts, fill=col, width=1)
    return img.filter(ImageFilter.GaussianBlur(0.4))


def despeckle(im, min_px=90, join=5):
    """Drop stray specks: alpha islands smaller than min_px (after joining
    neighbours within `join` px) are erased, so no loose dots float around."""
    import numpy as np
    a = im.getchannel("A")
    m = np.asarray(a.filter(ImageFilter.MaxFilter(join))) > 40
    h, w = m.shape
    seen = np.zeros_like(m); keep = np.zeros_like(m)
    ys, xs = np.nonzero(m)
    for y0, x0 in zip(ys.tolist(), xs.tolist()):
        if seen[y0, x0]: continue
        stack = [(y0, x0)]; seen[y0, x0] = True; comp = []
        while stack:
            y, x = stack.pop(); comp.append((y, x))
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                yy, xx = y + dy, x + dx
                if 0 <= yy < h and 0 <= xx < w and m[yy, xx] and not seen[yy, xx]:
                    seen[yy, xx] = True; stack.append((yy, xx))
        if len(comp) >= min_px:
            cy, cx = zip(*comp); keep[list(cy), list(cx)] = True
    arr = np.asarray(im).copy(); arr[..., 3] = np.where(keep, arr[..., 3], 0)
    return Image.fromarray(arr, "RGBA")


def add_petals(im, seed=5):
    """The chamomile's white petals are almost the colour of the cream cloth and
    get lost in the cut-out, so stitch them back: satin-stitch petals radiating
    from every yellow centre, drawn under the centre."""
    import numpy as np
    rng = np.random.default_rng(seed)
    arr = np.asarray(im).astype(int)
    yellow = (arr[..., 0] > 195) & (arr[..., 1] > 130) & (arr[..., 0] - arr[..., 2] > 120) & (arr[..., 3] > 160)
    ymask = Image.fromarray((yellow * 255).astype("uint8")).filter(ImageFilter.MaxFilter(5))
    ya = np.asarray(ymask) > 0
    h, w = ya.shape; seen = np.zeros_like(ya); centres = []
    for y0 in range(0, h, 2):
        for x0 in range(0, w, 2):
            if ya[y0, x0] and not seen[y0, x0]:
                stack = [(y0, x0)]; seen[y0, x0] = 1; pts = []
                while stack:
                    y, x = stack.pop(); pts.append((y, x))
                    for yy, xx in ((y+1, x), (y-1, x), (y, x+1), (y, x-1)):
                        if 0 <= yy < h and 0 <= xx < w and ya[yy, xx] and not seen[yy, xx]:
                            seen[yy, xx] = 1; stack.append((yy, xx))
                if len(pts) > 120:
                    ys, xs = zip(*pts); centres.append((sum(xs) / len(xs), sum(ys) / len(ys), (len(pts) / 3.14) ** .5))
    S = 3
    layer = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    for cx, cy, r in centres:
        n = int(rng.integers(11, 15)); off = rng.uniform(0, 6.28)
        for k in range(n):
            ang = off + k * 6.283 / n + rng.uniform(-.12, .12)
            L = r * rng.uniform(2.1, 2.7); W = r * 0.55
            for j in range(9):                       # satin stitches along the petal
                f = (j - 4) / 4 * W / 2
                px, py = -math.sin(ang) * f, math.cos(ang) * f
                x1, y1 = cx + math.cos(ang) * r * .6 + px * .5, cy + math.sin(ang) * r * .6 + py * .5
                x2, y2 = cx + math.cos(ang) * L + px * (1 - abs(f) / W), cy + math.sin(ang) * L + py * (1 - abs(f) / W)
                g = int(rng.integers(225, 252))
                d.line([(x1 * S, y1 * S), (x2 * S, y2 * S)], fill=(g, g, g - 8, 255), width=S + 1)
            d.line([(cx * S, cy * S), ((cx + math.cos(ang) * L * .95) * S, (cy + math.sin(ang) * L * .95) * S)], fill=(190, 186, 176, 160), width=1)
    layer = layer.resize((w, h), Image.LANCZOS)
    out = Image.alpha_composite(im.convert("RGBA"), layer)
    centre_px = im.copy(); centre_px.putalpha(ymask)
    return Image.alpha_composite(out, centre_px)


def flood_alpha(im, tol=18):
    """Transparent background for the sticker: flood-fill from the corners."""
    rgb = im.convert("RGB")
    mask = Image.new("L", rgb.size, 0)
    w, h = rgb.size
    work = rgb.copy()
    for seed in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]:
        ImageDraw.floodfill(work, seed, (255, 0, 255), thresh=tol)
    r, g, b = work.split()
    magenta = ImageChops.multiply(
        ImageChops.multiply(r.point(lambda v: 255 if v == 255 else 0), g.point(lambda v: 255 if v == 0 else 0)),
        b.point(lambda v: 255 if v == 255 else 0))
    alpha = ImageChops.invert(magenta).filter(ImageFilter.GaussianBlur(0.8))
    out = rgb.convert("RGBA")
    out.putalpha(alpha)
    return out.crop(alpha.point(lambda v: 255 if v > 20 else 0).getbbox())


def torn_paper(im, seed=7, depth=0.045):
    """Give a linen tile ragged, torn edges with a pale fibrous rim."""
    rgb = im.convert("RGB")
    w, h = rgb.size
    rnd = random.Random(seed)
    d = depth * min(w, h)

    def edge(length, n=140):
        # two scales of wobble: slow waves + fine fibres; ends pinned at d
        waves = [rnd.uniform(0, 6.28) for _ in range(3)]
        out = []
        for i in range(n + 1):
            t = i / n
            slow = sum(0.33 * math.sin(t * (2 + k * 3) * 3.14 + waves[k]) for k in range(3))
            fine = rnd.uniform(-0.18, 0.18)
            pin = min(1.0, 8 * t, 8 * (1 - t))
            out.append((d + (length - 2 * d) * t, d * (1 + pin * (0.55 * slow + fine))))
        return out

    poly = [(x, y) for x, y in edge(w)]
    poly += [(w - y, x) for x, y in edge(h)]
    poly += [(w - x, h - y) for x, y in edge(w)]
    poly += [(y, h - x) for x, y in edge(h)]
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).polygon(poly, fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(0.9))
    rim = ImageChops.subtract(mask, mask.filter(ImageFilter.MinFilter(11)))
    light = Image.new("RGB", (w, h), (252, 249, 241))
    rgb = Image.composite(light, rgb, rim.point(lambda v: int(v * 0.85)))
    out = rgb.convert("RGBA")
    out.putalpha(mask)
    return out


# --- photos (white frames removed, CSS draws the polaroid frame) -----------
pics = SRC / "pictures"
save_jpg(strip_white_frame(Image.open(pics / "city_hall_white_frame.png")), "photo-city-hall.jpg", 1300)
save_jpg(strip_white_frame(Image.open(pics / "golden_gate_white_frame.png")), "photo-golden-gate.jpg", 1300)
save_jpg(strip_white_frame(Image.open(pics / "dancing_white_frame.png")), "photo-dancing.jpg", 1300)
canyon = EXTRA / "canyon.png"
if canyon.exists():
    save_jpg(Image.open(canyon), "photo-canyon.jpg", 1300)

def build_embroideries():
    # --- embroidery tiles -------------------------------------------------------
    trees = drop_linen(fit(linen_to_alpha(Image.open(SEL / "Trio di sequoie ricamate sul lino.png")), 1500))
    save_webp(sew(trees), "emb-sequoias.webp", 1500)
    # the three trees, separately, so each can stand from the bottom of the page
    for x0, x1, name in [(250, 554, "tree-left"), (554, 985, "tree-mid"), (985, 1265, "tree-right")]:
        t = trees.crop((x0, 0, x1, trees.height))
        t = t.crop(t.split()[3].point(lambda v: 255 if v > 40 else 0).getbbox())
        t = t.resize((t.width, int(t.height * 1.3)), Image.LANCZOS)   # longer, slimmer trees
        save_webp(despeckle(sew(t), 80000, 9), name + ".webp", 1300)   # drops stray bits of the neighbouring tree
    cf = Image.open(SEL / "Fiordaliso ricamato su lino avorio.png")
    cf_cut = linen_to_alpha(cf)
    save_webp(sew(fit(cf_cut, 900)), "emb-cornflower.webp", 900)
    # tight crop so the tall cornflower can grow from the bottom edge of page 1
    save_webp(sew(cf_cut.crop(cf_cut.split()[3].point(lambda v: 255 if v > 40 else 0).getbbox())), "cornflower-tall.webp", 1100)
    save_webp(sew(fit(linen_to_alpha(Image.open(SEL / "Papavero Ricamato su Tela Crema.png")), 1000)), "emb-poppy.webp", 1000)

    # daisy tile: cut from the triptych exactly as it is placed in Ana's PDF (page 1),
    # expressed in the tile's own upright frame (the page rotates it with CSS)
    tri = Image.open(SEL / "Trittico botanico ricamato su lino.png").convert("RGB")
    W, H = tri.size
    PH = 803.25
    B, C, A = (100.2751, PH - 566.408), (206.4462, PH - 621.8792), (162.3112, PH - 447.6719)  # pdf clip corners
    ma, mb, mc, md, me, mf = -139.145, 266.3213, -199.741, -104.3587, 317.8192, 528.9202      # image matrix
    det = ma * md - mb * mc
    scale = 6
    tw = int(math.dist(B, C) * scale); th = int(math.dist(B, A) * scale)
    tile = Image.new("RGB", (tw, th))
    px = tile.load(); src = tri.load()
    for j in range(th):
        for i in range(tw):
            u, v = i / tw, j / th
            qx = B[0] + u * (C[0] - B[0]) + v * (A[0] - B[0])
            qy = PH - (B[1] + u * (C[1] - B[1]) + v * (A[1] - B[1]))
            x, y = qx - me, qy - mf
            s_ = (md * x - mc * y) / det
            t_ = (-mb * x + ma * y) / det
            sx, sy = int(s_ * W), int((1 - t_) * H)
            px[i, j] = src[min(W - 1, max(0, sx)), min(H - 1, max(0, sy))]
    save_webp(despeckle(despeckle(sew(fit(linen_to_alpha(tile, bright_keep=True), 900)), 16000, 21), 160, 5), "emb-daisies.webp", 900)

    bot = Image.open(SEL / "Ricamo botanico con papavero e melograno.png")
    w, h = bot.size
    bot_cut = linen_to_alpha(bot, bright_keep=True, solid_red=True, petal_zone=0.04, texture_petals=True, petal_box=(0, .3, .37, .72),
                             peel_boxes=[(.655, .505, .765, .585), (.52, .63, .585, .68)])
    save_webp(despeckle(despeckle(sew(fit(bot_cut, 1100)), 16000, 21), 500, 7), "emb-botanical.webp", 1100)
    w, h = bot_cut.size
    pom = linen_to_alpha(bot, fill_holes=True).crop((int(.525 * w), int(.50 * h), int(.79 * w), int(.745 * h)))
    # fruit only: drop the olive leaves and stems
    import numpy as np
    pa = np.asarray(pom).astype(int)
    r_, g_, b_ = pa[..., 0], pa[..., 1], pa[..., 2]
    leafy = (r_ - g_ < 28) & ((r_ + g_) / 2 - b_ > 30) & ((r_ + g_ + b_) / 3 < 205)
    keep = Image.fromarray(((~leafy) * 255).astype("uint8")).filter(ImageFilter.MedianFilter(7))
    pom.putalpha(ImageChops.darker(pom.split()[3], keep))
    save_webp(sew(largest_part(pom)), "emb-pomegranate.webp", 500)

    mtn = white_to_alpha(Image.open(SEL / "Montagne Ricamate a Colori Vibranti.png"))
    mtn = mtn.crop(mtn.split()[3].point(lambda v: 255 if v > 30 else 0).getbbox())
    mtn = mtn.resize((mtn.width, int(mtn.height * 1.3)), Image.LANCZOS)   # a little taller, but every ridge of the original stays readable
    mtn = drop_linen(fit(mtn, 1900), 165, 50)
    save_webp(sew(mtn), "emb-mountains.webp", 1900)
    # the long range for page 2: the same mountains carried on to the right by a
    # second, lower run of peaks (mirrored and overlapped, so it reads as one range)
    more = mtn.transpose(Image.FLIP_LEFT_RIGHT)
    more = more.resize((int(more.width * .74), int(more.height * .74)), Image.LANCZOS)
    rng_im = Image.new("RGBA", (mtn.width + int(more.width * .80), mtn.height), (0, 0, 0, 0))
    rng_im.alpha_composite(more, (mtn.width - int(more.width * .20), mtn.height - more.height))
    rng_im.alpha_composite(mtn, (0, 0))
    save_webp(sew(rng_im), "emb-range.webp", 2400)



for PAPER in ("night", "day"):   # the same embroideries, sewn into navy paper and into cream paper
    build_embroideries()

# --- the couple sticker: logo + favicons -----------------------------------
sticker = EXTRA / "sticker.png"
if sticker.exists():
    logo = flood_alpha(Image.open(sticker))
    for size, name in [(64, "favicon.png"), (180, "apple-touch-icon.png")]:
        sq = Image.new("RGBA", (max(logo.size),) * 2, (0, 0, 0, 0))
        sq.paste(logo, ((sq.width - logo.width) // 2, (sq.height - logo.height) // 2), logo)
        sq.resize((size, size), Image.LANCZOS).save(OUT / name)

navy_paper().save(OUT / "navy-paper.jpg", quality=88)
navy_paper(seed=12, base=(243, 235, 221), amp=0.3).save(OUT / "cream-paper.jpg", quality=88)   # day version
print("done ->", OUT)
