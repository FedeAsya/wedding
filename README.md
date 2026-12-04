# Asya e Federico — wedding site

Plain static site: no build step, works by double-clicking `index.html`.

| File | What it is |
|---|---|
| `content.js` | **All the words** (names, date, place, page-2 text) and the two effect switches. Edit this. |
| `index.html` | Structure of the two pages. |
| `style.css` | Palette (from `asya_fede_palette_definitiva.png`), fonts, collage positions. |
| `main.js` | Crochet intro, the mountain that travels between pages, page reveal. |
| `assets/img/` | Web-sized images made from `visual_references/` by `tools/prepare_images.py`. |

**Effects** (in `content.js` → `effects`): `intro` (crochet chain before page 1, once per visit)
and `crochetNames` (yarn-stitched names). Preview either way without editing:
`index.html?intro=1&yarn=0`.

**Moving a piece of the collage:** in `style.css`, each piece has a line like
`.p-cityhall { --x: 2; --y: 6; --w: 22; --r: -2.5; }` (left %, top %, width %, rotation°).
Phone layout has its own block under `@media (max-width: 720px)`.
