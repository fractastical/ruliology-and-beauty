#!/usr/bin/env python3
# /// script
# requires-python = ">=3.13"
# dependencies = ["numpy==2.5.5", "scipy==1.18.1", "pillow==13.0.0"]
# ///
import sys, json, numpy as np
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
import rulioorganism_reanalysis as R
from scipy.optimize import linear_sum_assignment
from PIL import Image
def feats(lut):
    g, _ = R.grid_of(lut, 1500); o = g > 0
    return dict(L=g.shape[0], width=g.shape[1], ink=float(o.mean()), rowgap=R.row_gap(o), holes=R.hole_fraction(o)), g
champ = []
for m in R.PILOT["records"]["evolved_sym_long"]:
    f, g = feats(R.T2O_lut(m["genome"])); champ.append({"genome": m["genome"], **f})
unsel = []
for l in open(sys.argv[1]):
    h = json.loads(l); f, g = feats(np.array(h["genome"], np.uint8)[R.T2O]); unsel.append({"seed": h["seed"], "genome": "".join(map(str, h["genome"])), **f})
keys = ["L", "width", "ink", "rowgap"]
X = lambda S: np.array([[np.log(s["L"]), np.log(s["width"]), s["ink"], s["rowgap"]] for s in S])
A, B = X(champ), X(unsel); sd = np.vstack([A, B]).std(0)
C = (((A[:, None] - B[None]) / sd) ** 2).sum(-1); r, c = linear_sum_assignment(C)
d = np.sqrt(C[r, c]); order = np.argsort(d)
def smd(a, b): return float((a.mean() - b.mean()) / np.sqrt((a.var() + b.var()) / 2))
print(f"champions {len(champ)}, unselected {len(unsel)}, pairs {len(r)}")
for q, name in [(None, "all pairs")] + [(k, f"best {k}") for k in (40, 60)]:
    idx = order if q is None else order[:q]
    print(name, {k: round(smd(A[r[idx], i], B[c[idx], i]), 2) for i, k in enumerate(["logL", "logW", "ink", "rowgap"])}, "max dist", round(float(d[idx].max()), 2))
print("champion L median", np.median([s["L"] for s in champ]), "unselected L median", np.median([s["L"] for s in unsel]))
print("champion width median", np.median([s["width"] for s in champ]), "unselected width median", np.median([s["width"] for s in unsel]))
pairs = [{"champion": champ[r[i]], "unselected": unsel[c[i]], "distance": float(d[i])} for i in order]
json.dump(pairs, open("pairs.json", "w"))
# render 6 pairs spanning the match quality
tiles = []
for i in np.linspace(0, min(59, len(order) - 1), 6).astype(int):
    p = pairs[i]
    for s in (p["champion"], p["unselected"]):
        g, _ = R.grid_of(np.array([int(x) for x in s["genome"]], np.uint8)[R.T2O] if isinstance(s["genome"], str) else R.T2O_lut(s["genome"]), 1500)
        o = (g > 0)[:520]; w = o.shape[1]; c0 = max(0, (w - 240) // 2); o = o[:, c0:c0 + 240]
        img = np.full((520, 240), 255, np.uint8); img[:o.shape[0], (240 - o.shape[1]) // 2:(240 - o.shape[1]) // 2 + o.shape[1]] = np.where(o, 40, 255)
        tiles.append(img); tiles.append(np.full((520, 4), 255, np.uint8))
    tiles.append(np.full((520, 24), 180, np.uint8))
Image.fromarray(np.hstack(tiles)).save("pairs.png")
