#!/usr/bin/env python3
# /// script
# requires-python = ">=3.13"
# dependencies = ["numpy==2.5.5", "scipy==1.18.1", "pillow==13.0.0", "matplotlib", "pandas", "statsmodels", "scikit-learn"]
# ///
"""Paper figures drawn with the summary video's own code (same regrown organisms, palette and checks).

Writes figures/rulio_still_{evolution,engines,freeze,matched,traits}.png
"""
import runpy
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
V = runpy.run_path(str(ROOT / "scripts/rulioorganism_video.py"), run_name="video")
Image, ImageDraw, np = V["Image"], V["ImageDraw"], V["np"]
OUT = ROOT / "figures"

def save(im, name): im.save(OUT / f"rulio_still_{name}.png", optimize=True); print(name, im.size)

# 1. evolution: the last six improvements of one lineage (seed 3, 300 mutations, cap 400), all at 2 px per cell
L = V["LINEAGE"]; big, seen = [], set()   # the last six distinct lifetimes (earlier stages are a few cells)
for i, b in enumerate(L):
    if b["fitness"] not in seen: big.append(i); seen.add(b["fitness"])
idx = big[-6:]
tiles = [(V["org"](V["grid"](L[i]["genome"], 400), 2), L[i]["fitness"]) for i in idx]
hmax = max(im.height for im, _ in tiles); cw = max(320, max(im.width for im, _ in tiles) + 30)
c = Image.new("RGB", (6 * cw + 40, hmax + 110), tuple(V["BG"]))
for j, (im, fit) in enumerate(tiles):
    cx = 20 + j * cw + cw // 2; V["paste"](c, im, cx, 30)
    V["text"](c, (cx, hmax + 55), f"lifetime {fit}", 26, V["MUTED"], "medium", "ma")
save(c, "evolution")
# 2. engines: the finished frame of the five-engine scene
save(V["s_engines"](7.0, 7.0), "engines")
# 3. freeze: lineage 70 at four of its improvements, first 110 rows at 4 px per cell, first 10 rows boxed
CONS, CG = V["CONS"], V["CONS_G"]; n = len(CONS); ks = [2, n // 3, 2 * n // 3, n - 1]   # first 10 rows identical from CONS[2] on (checked)
rows, cols, px = 110, 150, 4; tiles = []
for k in ks:
    g = CG[k]; x0 = max(0, g.shape[1] // 2 - cols // 2); view = g[:rows, x0:x0 + cols]
    im = V["org"](view, px); d = ImageDraw.Draw(im); ink = np.nonzero(view[:10].any(0))[0]
    if len(ink): d.rectangle([ink.min() * px - 6, 0, (ink.max() + 1) * px + 5, 10 * px + 4], outline=tuple(V["ACCENT"]), width=2)
    tiles.append((im, CONS[k]["fitness"]))
tw = max(im.width for im, _ in tiles) + 40; th = max(im.height for im, _ in tiles)
c = Image.new("RGB", (4 * tw, th + 90), tuple(V["BG"]))
for j, (im, fit) in enumerate(tiles):
    cx = j * tw + tw // 2; V["paste"](c, im, cx, 20)
    V["text"](c, (cx, th + 40), f"lifetime {fit}", 26, V["MUTED"], "medium", "ma")
save(c, "freeze")
# 4. matched pair (colour pilot): evolved vs never evolved, cropped to the organisms and their labels
f = V["s_matched"](7.5, 7.5); a = np.asarray(f).astype(int); bg = np.array(V["BG"])
m = (np.abs(a - bg).max(2) > 30); m[:, :740] = False
left = np.nonzero(m[700:].any(0))[0].min()          # organisms reach below the text block; text does not
m[:, :left] = False; ys, xs = np.nonzero(m)
save(f.crop((max(left - 20, xs.min() - 20), max(0, ys.min() - 40), min(V["W"], xs.max() + 40), min(V["H"], ys.max() + 40))), "matched")
# 5. image traits panel
save(V["s_traits"](6.5, 6.5), "traits")
