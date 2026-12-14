#!/usr/bin/env python3
# /// script
# requires-python = ">=3.13"
# dependencies = ["numpy==2.5.5", "scipy==1.18.1", "pillow==13.0.0", "pandas"]
# ///
"""v4 PILOT stimuli (exploratory; nothing launched): colour, whole-life display.

Two kinds of test trial, both shown in the same colour whole-life display:
  evolution  random champion vs its lifetime-matched unselected rule
  curation   curated champion vs random champion
"Curated" = the 20 champions scoring highest on z(width) - z(holes) - z(texture fineness), measured on
the v3 plates (a "Wolfram-like" criterion: see the comment at the curated set below).
The other 59 champions are the "random" pool.

Display, identical for every rule:
  * the whole life, from the seed to the last live row;
  * colours as in Wolfram's essay; our colour index k maps to a fixed colour (1 teal, 2 purple,
    3 yellow, 4 red) for every rule, never tuned per rule;
  * each organism scaled (area-averaged) to fill the plate height (PLATE_H), centred; organisms that
    would be wider than PLATE_W at that scale are scaled down to fit the width instead.

Run from the repository root: uv run scripts/rulioorganism_v4_pilot_stimuli.py
Writes studies/rulioorganism_v4_pilot/stimuli/{plates/*.png, manifest.csv, pairs.csv, preview.png}.
"""
import csv, json, pathlib, sys
import numpy as np, pandas as pd
from PIL import Image
from scipy.optimize import linear_sum_assignment

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import rulioorganism_reanalysis as R  # noqa: E402

OUT = ROOT / "studies/rulioorganism_v4_pilot/stimuli"; (OUT / "plates").mkdir(parents=True, exist_ok=True)
CAP, PLATE_W, PLATE_H, N_CURATED = 1500, 400, 900, 20
PALETTE = np.array([[255, 255, 255], [15, 206, 172], [124, 77, 251], [249, 202, 6], [238, 80, 7]], np.uint8)
R.compile_engine()


def grid(lut):
    g, dead = R.grid_of(np.asarray(lut, np.uint8), CAP)
    assert dead, "every stimulus must die within the cap"
    return g


def render(g):
    h, w = g.shape
    s = min(PLATE_H / h, PLATE_W / w)
    big = Image.fromarray(PALETTE[g])                      # 1 px per cell, RGB
    tw, th = max(1, round(w * s)), max(1, round(h * s))
    im = big.resize((tw, th), Image.BOX if s < 1 else Image.NEAREST)
    plate = Image.new("RGB", (PLATE_W, PLATE_H), "white")
    plate.paste(im, ((PLATE_W - tw) // 2, (PLATE_H - th) // 2))
    return plate, s


# ---- rules
champ = [{"name": f"champion_{i:02d}", "source": f"sweep seed {m['seed']}", "lut": R.T2O_lut(m["genome"])}
         for i, m in enumerate(R.PILOT["records"]["evolved_sym_long"])]
unsel = []
for f in ["studies/rulioorganism_2afc_v3/design/unselected_long_lived.jsonl",
          "studies/rulioorganism_2afc_v3/design/unselected_long_lived_30M.jsonl"]:
    for line in open(ROOT / f):
        h = json.loads(line)
        unsel.append({"source": f"{pathlib.Path(f).stem} seed {h['seed']}", "lut": np.array(h["genome"], np.uint8)[R.T2O]})
seen, u2 = set(), []
for u in unsel:
    k = bytes(u["lut"])
    if k not in seen: seen.add(k); u2.append(u)
unsel = u2
for s in champ + unsel:
    g = grid(s["lut"]); s["g"] = g; s["L"], s["W"] = g.shape; s["ink"] = float((g > 0).mean())

# ---- curated set: a simple "Wolfram-like" criterion, equal weights on three standardised features of
# the v3 plates: wider, fewer holes, coarser texture. These are the properties on which (a) raters'
# one-feature-at-a-time choices pointed the same way and (b) the organism Wolfram features is extreme.
# (The joint feature model was not used: its features overlap heavily and its signs are unstable.)
P = pd.read_csv(ROOT / "studies/beauty_features/plate_features.csv")
V = P[(P.study == "v3") & (P.type == "champion")].set_index("plate")
z = lambda x: (x - x.mean()) / x.std()
sc = z(V["width"]) - z(V["holes_per_1000"]) - z(V["texture_fineness"])
for c in champ: c["score"] = float(sc[c["name"]])
ranked = sorted(champ, key=lambda c: -c["score"])
curated = {c["name"] for c in ranked[:N_CURATED]}
for c in champ: c["group"] = "curated" if c["name"] in curated else "random"

# ---- lifetime-first matching of the random champions to unselected rules
rand = [c for c in champ if c["group"] == "random"]
X = lambda S: np.array([[np.log(s["L"]), np.log(s["W"]), s["ink"]] for s in S])
A, B = X(rand), X(unsel); sd = np.vstack([A, B]).std(0); wts = np.array([4.0, 1.0, 1.0])  # lifetime weighted most
C = ((((A[:, None] - B[None]) / sd) ** 2) * wts).sum(-1)
r, c = linear_sum_assignment(C)
pairs = []
for i, j in zip(r, c):
    u = unsel[j]; u["name"] = rand[i]["name"].replace("champion", "unselected"); u["group"] = "unselected"
    pairs.append({"champion": rand[i]["name"], "control": u["name"],
                  "L_ratio": round(u["L"] / rand[i]["L"], 3), "distance": round(float(np.sqrt(C[i, j])), 3)})
used = [unsel[j] for j in c]

def smd(a, b): return round(float((np.mean(a) - np.mean(b)) / np.sqrt((np.var(a) + np.var(b)) / 2)), 2)
balance = {k: smd([s[k] for s in rand], [s[k] for s in used]) for k in ("L", "W", "ink")}
balance["max_lifetime_ratio_off_by"] = round(max(abs(np.log(p["L_ratio"])) for p in pairs), 3)
balance["curated_vs_random_champions"] = {k: smd([s[k] for s in champ if s["group"] == "curated"],
                                                  [s[k] for s in rand]) for k in ("L", "W", "ink")}

# ---- render
rows = []
for s in champ + used:
    plate, scale = render(s["g"]); plate.save(OUT / "plates" / f"{s['name']}.png", optimize=True)
    rows.append({"plate": s["name"], "group": s["group"], "source": s["source"], "lifetime": s["L"], "width": s["W"],
                 "ink": round(s["ink"], 4), "scale_px_per_cell": round(scale, 3),
                 "curation_score": round(s.get("score", float("nan")), 3) if "score" in s else ""})
with open(OUT / "manifest.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
with open(OUT / "pairs.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(pairs[0])); w.writeheader(); w.writerows(pairs)
json.dump(balance, open(OUT / "balance.json", "w"), indent=1)

# preview: 3 evolution pairs and 3 curated champions next to random ones
def tile(names):
    ims = [Image.open(OUT / "plates" / f"{n}.png").resize((PLATE_W // 2, PLATE_H // 2), Image.BOX) for n in names]
    W = Image.new("RGB", (len(ims) * (PLATE_W // 2 + 12), PLATE_H // 2), (200, 200, 200))
    for i, im in enumerate(ims): W.paste(im, (i * (PLATE_W // 2 + 12), 0))
    return W
ps = sorted(pairs, key=lambda p: p["distance"])
ev = tile(sum([[p["champion"], p["control"]] for p in ps[:: len(ps) // 3][:3]], []))
cu = tile(sum([[a["name"], b["name"]] for a, b in zip(ranked[:3], rand[:3])], []))
prev = Image.new("RGB", (max(ev.width, cu.width), ev.height + cu.height + 20), "white")
prev.paste(ev, (0, 0)); prev.paste(cu, (0, ev.height + 20)); prev.save(OUT / "preview.png")
print(json.dumps(balance, indent=1))
print("scales px/cell: min", min(r["scale_px_per_cell"] for r in rows), "median", np.median([r["scale_px_per_cell"] for r in rows]))
print("curated:", sorted(curated))
