"""Make emb-stems.webp from emb-botanical.webp (night and day): the bouquet with only its stems.

Page 0 first sews the stems alone; the leaves and flowers then appear together. Nothing is redrawn: the stems
keep their original stitches, the rest of the picture is simply left out.

  python3 tools/bouquet_stems.py            (about a minute; run again after tools/clean_cutouts.py)

How: from the foot of the bouquet the shortest way THROUGH the embroidery to each flower is found; that way is
the stem, in one unbroken line. A narrow band of the picture is kept along it. The same lines are written into
main.js (between STEMS-BEGIN and STEMS-END), where page 0 sews along them.
All positions are in a 1000 x 1000 frame laid over the picture.
"""
import heapq
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

IMG = Path(__file__).resolve().parent.parent / "assets" / "img"

FOOT = (540, 905)
# where each stem ends (at its flower), and the width of the band kept along it
ENDS = [((398, 266), 10), ((662, 268), 10), ((778, 264), 8), ((568, 652), 10),            # poppy, cornflower, its bud, pomegranate
        ((186, 410), 8), ((256, 452), 8), ((296, 512), 8), ((186, 612), 8),               # four daisies
        ((96, 458), 8), ((350, 614), 8)]                                                  # two small buds
FOOT_W = 13
# places where the flowers sit (kept out of the stems picture): cx, cy, rx, ry
FLOWERS = [(343, 200, 142, 114), (668, 204, 90, 64), (780, 254, 26, 26), (664, 630, 116, 118), (182, 392, 46, 42),
           (257, 447, 46, 42), (297, 510, 46, 42), (170, 612, 46, 44), (95, 453, 18, 18), (350, 610, 16, 16)]
# a leaf stalk that touches two stems would be a short cut: the way may not pass here (x, y, radius)
CUTS = [(503, 622, 9)]
G = 900   # the search runs on a 900 x 900 copy of the picture


def ways(im):
    """Shortest ways through the embroidery from the foot to every stem end, as lists of (x, y) in the frame."""
    a = np.asarray(im.getchannel("A").resize((G, G), Image.LANCZOS), float)
    solid = a > 110
    mid = np.asarray(Image.fromarray((solid * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(2.5)), float) / 255
    cost = np.where(solid, 1 + 5 * (1 - mid), 60.0)        # cheapest in the middle of a stem; cloth is very dear
    k = G / 1000
    yy, xx = np.mgrid[0:G, 0:G]
    for cx, cy, r in CUTS: cost[(xx - cx * k) ** 2 + (yy - cy * k) ** 2 < (r * k) ** 2] = 1e6

    def near(p):
        x, y = int(p[0] * k), int(p[1] * k)
        ys, xs = np.nonzero(solid[max(0, y - 25):y + 26, max(0, x - 25):x + 26])
        i = np.argmin((ys - min(y, 25)) ** 2 + (xs - min(x, 25)) ** 2)
        return (max(0, y - 25) + ys[i], max(0, x - 25) + xs[i])

    src = near(FOOT); goals = [near(e) for e, _ in ENDS]; left = set(goals)
    dist = np.full((G, G), np.inf); prev = np.full((G, G, 2), -1, np.int32)
    dist[src] = 0; heap = [(0.0, src[0], src[1])]
    while heap and left:
        d, y, x = heapq.heappop(heap)
        if d > dist[y, x]: continue
        left.discard((y, x))
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                ny, nx = y + dy, x + dx
                if (dy or dx) and 0 <= ny < G and 0 <= nx < G:
                    nd = d + cost[ny, nx] * (1.414 if dy and dx else 1)
                    if nd < dist[ny, nx]:
                        dist[ny, nx] = nd; prev[ny, nx] = (y, x); heapq.heappush(heap, (nd, ny, nx))
    out = []
    for g in goals:
        line = [g]
        while tuple(line[-1]) != src: line.append(tuple(prev[line[-1][0], line[-1][1]]))
        pts = np.array(line[::-1], float)[:, ::-1] / k
        pad = np.pad(pts, ((6, 6), (0, 0)), mode="edge")                                  # smooth the pixel steps away
        out.append(np.stack([np.convolve(pad[:, i], np.ones(13) / 13, mode="valid") for i in (0, 1)], 1))
    return out


def stems(im, lines):
    k = im.width / 1000
    band = Image.new("L", im.size, 0); dr = ImageDraw.Draw(band)
    for line, (_, wd) in zip(lines, ENDS):
        for x, y in line * k:
            w = (FOOT_W if y / k > 775 else wd) * k / 2
            dr.ellipse([x - w, y - w, x + w, y + w], fill=255)
    hole = Image.new("L", im.size, 0); dh = ImageDraw.Draw(hole)
    for cx, cy, rx, ry in FLOWERS:
        dh.ellipse([(cx - rx) * k, (cy - ry) * k, (cx + rx) * k, (cy + ry) * k], fill=255)
    keep = (np.asarray(band) > 0) & (np.asarray(hole) == 0)
    soft = np.asarray(Image.fromarray((keep * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(1.0)), float) / 255
    out = np.asarray(im).copy()
    out[..., 3] = (out[..., 3] * np.clip(soft * 1.5, 0, 1)).astype("uint8")
    return Image.fromarray(out, "RGBA")


if __name__ == "__main__":
    night = Image.open(IMG / "emb-botanical.webp").convert("RGBA")
    lines = ways(night)
    for folder in (IMG, IMG / "day"):
        im = Image.open(folder / "emb-botanical.webp").convert("RGBA")
        stems(im, lines).save(folder / "emb-stems.webp", quality=92, method=6)
        print(folder / "emb-stems.webp")
    js = IMG.parent.parent / "main.js"; s = js.read_text(encoding="utf-8")
    a = s.index("// STEMS-BEGIN"); b = s.index("// STEMS-END")
    rows = ['  add("M' + " L".join("%.1f %.1f" % tuple(q) for q in list(l[::5]) + [l[-1]]) + '", %d);' % (w + 10) for l, (_, w) in zip(lines, ENDS)]
    js.write_text(s[:a] + "// STEMS-BEGIN (written by tools/bouquet_stems.py, do not edit by hand)\n" + "\n".join(rows) + "\n  " + s[b:], encoding="utf-8")
    print("main.js: %d stem lines" % len(rows))
