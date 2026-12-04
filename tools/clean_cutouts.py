"""Clean cut-outs of the embroideries (round 49).

The earlier pipeline (prepare_images.py) re-drew thread relief, frayed the outlines and
punched needle holes; at zoom that looked processed. This script does the opposite: it keeps
the original stitches pixel for pixel and only removes the cloth behind them with a soft,
colour-cleaned edge. The same file is used on the navy and on the cream paper.

Run:  python3 tools/clean_cutouts.py /path/to/visual_references
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

SRC = Path(sys.argv[1]) / "selected"
OUT = Path(__file__).resolve().parent.parent / "assets" / "img"


def blur(a, r):
    return np.asarray(Image.fromarray(np.clip(a, 0, 255).astype("uint8")).filter(ImageFilter.GaussianBlur(r))).astype(float)


def fill_islands(a, max_px):
    """Transparent islands smaller than max_px pixels, enclosed by opaque stitching, become opaque."""
    hole = a < 0.5
    h, w = hole.shape
    lab = np.zeros((h, w), np.int32); n = 0
    out = a.copy()
    ys, xs = np.nonzero(hole)
    for y, x in zip(ys, xs):
        if lab[y, x]: continue
        n += 1; stack = [(y, x)]; lab[y, x] = n; pts = []; edge = False
        while stack:
            cy, cx = stack.pop(); pts.append((cy, cx))
            if cy == 0 or cx == 0 or cy == h - 1 or cx == w - 1: edge = True
            for ny, nx in ((cy+1, cx), (cy-1, cx), (cy, cx+1), (cy, cx-1)):
                if 0 <= ny < h and 0 <= nx < w and hole[ny, nx] and not lab[ny, nx]:
                    lab[ny, nx] = n; stack.append((ny, nx))
        if not edge and len(pts) <= max_px:
            py, px = zip(*pts); out[py, px] = 1.0
    return out


def matte(im, t0=9.0, t1=24.0, w_dark=0.30, w_light=0.9, bg=None, petal_boxes=(), fill_px=0, erode=0, extra=None):
    """RGBA cut-out: cloth-coloured pixels become transparent.
    Distance from the cloth counts colour fully, darkness only a little (so the soft shadows
    the threads cast on the cloth go away) and lightness a lot (so white petals stay)."""
    rgb = np.asarray(im.convert("RGB")).astype(float)
    h, w, _ = rgb.shape
    if bg is None:
        edge = np.concatenate([rgb[:12].reshape(-1, 3), rgb[-12:].reshape(-1, 3), rgb[:, :12].reshape(-1, 3), rgb[:, -12:].reshape(-1, 3)])
        bg = np.median(edge, 0)
    # the cloth is not perfectly even: follow its slow changes of shade
    d0 = np.abs(rgb - bg).sum(-1)
    cloth = d0 < 30
    num = np.stack([blur(np.where(cloth, rgb[..., c], 0), 40) for c in range(3)], -1)
    den = blur(cloth * 255.0, 40) / 255.0
    B = np.where(den[..., None] > 0.15, num / np.maximum(den[..., None], 1e-3), bg)
    diff = rgb - B
    L = diff.mean(-1)
    chroma = diff - L[..., None]
    dist = np.sqrt((chroma ** 2).sum(-1) * 1.5 + (np.where(L < 0, w_dark, w_light) * L) ** 2)
    dist = blur(np.clip(dist * 4, 0, 255), 0.7) / 4          # the weave of the cloth is single pixels; calm it
    a = np.clip((dist - t0) / (t1 - t0), 0, 1)
    a = a * a * (3 - 2 * a)
    # white petals (daisies) are cloth-coloured but less pink than the cloth: find them by that, inside the given boxes
    for (fx0, fy0, fx1, fy1) in petal_boxes:
        ys, xs = slice(int(fy0 * h), int(fy1 * h)), slice(int(fx0 * w), int(fx1 * w))
        rb = (rgb[..., 0] - rgb[..., 2])[ys, xs]; Brb = (B[..., 0] - B[..., 2])[ys, xs]
        d = blur(np.clip(Brb - rb + 100, 0, 255), 1.3) - 100
        sub = rgb[ys, xs]
        yellow = (sub[..., 0] > 200) & (sub[..., 1] > 150) & (sub[..., 2] < 130)            # the daisy hearts
        near = np.clip(blur(yellow * 255.0, 20) / 255 * 14, 0, 1)                            # petals grow around a heart
        lo = 4.0 - 3.3 * near
        p = np.clip((d - lo) / 3.0, 0, 1) * (L[ys, xs] > -30)
        p = np.clip((blur(p * 255, 2.0) / 255 - 0.22) / 0.3, 0, 1)                 # join the strokes of one petal
        p = p * np.clip((blur((p > 0.5) * 255.0, 7) / 255 - 0.10) / 0.08, 0, 1)   # no lonely specks of weave
        a[ys, xs] = np.maximum(a[ys, xs], p)
    if extra is not None:   # hand-checked outline of the daisy heads, so no petal is lost
        ex = np.asarray(extra.convert("L").resize((w, h))).astype(float) / 255
        # inside a daisy head the cloth between the petals is turned to white thread colour, so the whole head reads as a white daisy
        clothy = np.clip(ex - a, 0, 1)[..., None] * (rgb.mean(-1, keepdims=True) > 150)
        rgb = rgb * (1 - 0.6 * clothy) + np.array([253.0, 251.0, 246.0]) * 0.6 * clothy
        a = np.maximum(a, ex)
    # fill small cloth-coloured islands that are completely surrounded by stitching (pale petals, the pomegranate rind)
    if fill_px:
        a = fill_islands(a, fill_px)
    # close the pin-holes inside solid stitching (highlights that happen to match the cloth)
    solid = blur(a * 255, 2.2) / 255
    a = np.maximum(a, np.clip((solid - 0.80) / 0.15, 0, 1))
    # drop lonely specks of cloth texture
    support = blur((a > 0.5) * 255.0, 5) / 255
    a = a * np.clip((support - 0.035) / 0.06, 0, 1)
    if erode:   # on the navy paper a rim of pale cloth would show: pull the outline in a touch
        a = np.minimum(a, np.clip((blur(a * 255, erode) / 255 - 0.5) / 0.3, 0, 1))
    # clean the colour of half-transparent edge pixels (take the cloth out of them)
    al = a[..., None]
    F = np.where(al > 0.97, rgb, (rgb - (1 - al) * B) / np.maximum(al, 0.3))
    out = np.dstack([np.clip(F, 0, 255), a * 255]).astype("uint8")
    return Image.fromarray(out, "RGBA")


def keep_big(im, min_px):
    """Remove separate pieces smaller than min_px opaque pixels (stray bits of a neighbour)."""
    a = np.asarray(im)[..., 3] > 60
    h, w = a.shape
    lab = np.zeros((h, w), np.int32); n = 0; sizes = [0]
    ys, xs = np.nonzero(a)
    for y, x in zip(ys, xs):
        if lab[y, x]: continue
        n += 1; stack = [(y, x)]; lab[y, x] = n; c = 0
        while stack:
            cy, cx = stack.pop(); c += 1
            for ny, nx in ((cy+1, cx), (cy-1, cx), (cy, cx+1), (cy, cx-1), (cy+1, cx+1), (cy-1, cx-1), (cy+1, cx-1), (cy-1, cx+1)):
                if 0 <= ny < h and 0 <= nx < w and a[ny, nx] and not lab[ny, nx]:
                    lab[ny, nx] = n; stack.append((ny, nx))
        sizes.append(c)
    small = np.array(sizes) < min_px
    arr = np.asarray(im).copy()
    grow = blur(small[lab] * 255.0, 2) > 20
    arr[..., 3] = np.where((small[lab] & (lab > 0)) | (grow & (lab == 0)), 0, arr[..., 3])
    return Image.fromarray(arr, "RGBA")


def bbox_crop(im, thr=40):
    return im.crop(im.split()[3].point(lambda v: 255 if v > thr else 0).getbbox())


def save(im, name, long_side=None, night=True):
    if long_side and max(im.size) != long_side:
        k = long_side / max(im.size)
        im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    im.save((OUT if night else OUT / "day") / name, quality=92, method=6)
    print("night" if night else "day  ", name, im.size)


def fit(im, long_side):
    k = long_side / max(im.size)
    return im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)


def build_botanical(night):
    bot = matte(Image.open(SRC / "Ricamo botanico con papavero e melograno.png"), petal_boxes=[(0, .3, .4, .72)], fill_px=900, erode=0.6 if night else 0,
                extra=Image.open(Path(__file__).parent / "daisy_mask.png"))
    save(keep_big(bot, 40), "emb-botanical.webp", 1800, night)


def build(night):
    # night = for the navy paper: stricter about pale cloth round the stitches. day = for the cream paper.
    strict = dict(t0=12, t1=28, w_light=0.25, erode=1.0) if night else dict(w_light=0.5)

    # the flower combination (page 0 and page 3); it has white and pale petals, so lightness must count
    build_botanical(night)

    # the sequoias (page 1): cut from the trio, each made a little longer and slimmer as before
    trio_src = Image.open(SRC / "Trio di sequoie ricamate sul lino.png")
    k = max(trio_src.size) / 1500          # the crop lines below were chosen on a 1500 px wide copy
    trio = matte(trio_src, **strict)
    for x0, x1, name in [(250, 554, "tree-left"), (554, 985, "tree-mid")]:
        t = trio.crop((round(x0 * k), 0, round(x1 * k), trio.height))
        t = bbox_crop(keep_big(t, 4000))
        t = t.resize((t.width * 2, round(t.height * 2 * 1.3)), Image.LANCZOS)
        save(t, name + ".webp", None, night)

    # the cornflower with a long stem (page 2): one more piece of stem, as before
    cf = bbox_crop(keep_big(matte(Image.open(SRC / "Fiordaliso ricamato su lino avorio.png"), fill_px=400, **strict), 60))
    W, H = cf.size
    a = np.asarray(cf)[..., 3]
    cx = lambda y: np.nonzero(a[y - 6:y + 6].max(0) > 80)[0].mean()
    y0, y1 = int(.74 * H), int(.955 * H); dx = int(round(cx(y1) - cx(y0))); dy = y1 - y0
    seg = cf.crop((0, y0, W, y1)); tip = cf.crop((0, y1, W, H)); pad = abs(dx)
    out = Image.new("RGBA", (W + pad, H + dy), (0, 0, 0, 0))
    out.alpha_composite(cf.crop((0, 0, W, y1)), (pad, 0))
    out.alpha_composite(seg, (pad + dx, y0 + dy)); out.alpha_composite(tip, (pad + dx, y1 + dy))
    save(out.crop(out.getbbox()), "cornflower-long.webp", 2156, night)

    # the mountains (page 2): the range plus a second, lower run of the same peaks, mirrored
    mtn = bbox_crop(keep_big(matte(Image.open(SRC / "Montagne Ricamate a Colori Vibranti.png"), fill_px=600, **strict), 3000), 30)
    mtn = mtn.resize((mtn.width * 2, round(mtn.height * 2 * 1.3)), Image.LANCZOS)
    more = mtn.transpose(Image.FLIP_LEFT_RIGHT)
    more = more.resize((int(more.width * .74), int(more.height * .74)), Image.LANCZOS)
    rng = Image.new("RGBA", (mtn.width + int(more.width * .80), mtn.height), (0, 0, 0, 0))
    rng.alpha_composite(more, (mtn.width - int(more.width * .20), mtn.height - more.height))
    rng.alpha_composite(mtn, (0, 0))
    save(rng, "emb-range.webp", 4800, night)


if __name__ == "__main__":
    build(True)
    build(False)
