#!/usr/bin/env python3
# /// script
# requires-python = ">=3.13"
# dependencies = ["numpy==2.5.5", "scipy==1.18.1", "pillow==13.0.0", "pandas", "statsmodels", "scikit-learn", "matplotlib"]
# ///
"""EXPLORATORY: where does Wolfram's 'Basic Setup' organism sit among our 79 symmetric champions
on the plate features of scripts/rulioorganism_beauty_features.py, measured on whole lives?

The rule is studies/wolfram_figures/wolfram_basic_setup_rule.json (decoded from his figure); it is
grown from one seed cell of colour 4 (teal), as in his figure. Writes studies/wolfram_figures/showcase_features.json.
"""
import json, pathlib, sys, runpy
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import rulioorganism_reanalysis as R  # noqa: E402

# reuse the exact feature definitions without running the rest of the feature script
src = (ROOT / "scripts/rulioorganism_beauty_features.py").read_text()
ns = {"__file__": str(ROOT / "scripts/rulioorganism_beauty_features.py")}; exec(src[: src.index("EVOLVED = ")], ns); features = ns["features"]

def grow(lut, seed, cap=1500):
    cells, off, st = np.array([seed], np.uint8), 0, []
    for t in range(cap + 1):
        if cells.size == 0: break
        st.append((off, cells))
        if t == cap: break
        p = np.zeros(cells.size + 4, int); p[2:-2] = cells
        nx = lut[p[:-2] * 25 + p[1:-1] * 5 + p[2:]]; nz = np.flatnonzero(nx)
        if nz.size == 0: break
        off += int(nz[0]) - 1; cells = nx[nz[0]:nz[-1] + 1].astype(np.uint8)
    lo = min(o for o, _ in st); hi = max(o + c.size for o, c in st)
    g = np.zeros((len(st), hi - lo), np.uint8)
    for y, (o, c) in enumerate(st): g[y, o - lo:o - lo + c.size] = c
    return g

W = json.load(open(ROOT / "studies/wolfram_figures/wolfram_basic_setup_rule.json"))
lut = np.zeros(125, np.uint8)
for l, c, r, o in W["table"]: lut[l * 25 + c * 5 + r] = o
gw = grow(lut, W["seed_colour"])
fw = features(gw)
champs = [features(R.grid_of(R.T2O_lut(m["genome"]), 1500)[0]) for m in R.PILOT["records"]["evolved_sym_long"]]
keys = ["height", "width", "log_aspect", "fill", "colour_entropy", "complexity", "texture_fineness",
        "outline_jaggedness", "holes_per_1000", "mirror_symmetry"]
out = {"wolfram": {k: round(float(fw[k]), 4) for k in keys}, "champions_n": len(champs),
       "champion_median": {k: round(float(np.median([c[k] for c in champs])), 4) for k in keys},
       "wolfram_percentile_among_champions": {k: round(100 * float(np.mean([c[k] < fw[k] for c in champs])), 1) for k in keys}}
json.dump(out, open(ROOT / "studies/wolfram_figures/showcase_features.json", "w"), indent=1)
print(json.dumps(out, indent=1))
