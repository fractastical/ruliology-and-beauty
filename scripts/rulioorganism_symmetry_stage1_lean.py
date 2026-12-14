#!/usr/bin/env python3
# /// script
# requires-python = ">=3.13"
# dependencies = ["numpy==2.5.5", "scipy==1.18.1", "pillow==13.0.0", "pandas"]
# ///
"""Exploratory: how far do stage-1 asymmetric organisms lean, and does that predict the stage-1 result?
Lean = sideways travel of the row centre over the whole life (straight-line fit), in mean row widths
(same definition as the stage-2 eligibility rule). Pair results use first showings of included raters.
Writes studies/rulioorganism_symmetry/data/stage1_lean.json."""
import csv, json, pathlib, sys
import numpy as np, pandas as pd
from scipy import stats
ROOT = pathlib.Path(__file__).resolve().parent.parent; S = ROOT / "studies/rulioorganism_symmetry"
sys.path.insert(0, str(ROOT / "scripts"))
import rulioorganism_reanalysis as R  # noqa: E402
from rulioorganism_symmetry_upright_stimuli import lean  # noqa: E402
R.compile_engine()
man = {r["plate"]: r for r in csv.DictReader(open(S / "stimuli/manifest.csv"))}
drift = {}
for name, m in man.items():
    if m["plate"].startswith("asym_"):
        seed = int(m["source"].split()[-1]); fit, lut = R.evolve((seed, np.arange(125), 2000, 1500))
        g, dead = R.grid_of(np.array(lut, np.uint8), 1500); assert dead and g.shape[0] == int(m["lifetime"])
        drift[name] = lean(g)
r = pd.read_csv(S / "data/raters.csv"); d = pd.read_csv(S / "data/responses.csv")
d = d[(d.kind == "symmetry") & d.rater.isin(r[r.include].rater)]
d["asym"] = [l if l.startswith("asym_") else rr for l, rr in zip(d.left, d.right)]
pp = d.groupby("asym").sym_chosen.mean()
x = np.array([drift[a] for a in pp.index]); rho = stats.spearmanr(x, pp.values)
out = {"pairs_rated": int(len(pp)), "median_drift_widths_rated": round(float(np.median(x)), 3),
       "median_drift_widths_all40": round(float(np.median(list(drift.values()))), 3),
       "spearman_drift_vs_share": {"rho": round(float(rho.statistic), 3), "p": round(float(rho.pvalue), 3)},
       "per_pair": {a: {"drift": round(drift[a], 3), "share": round(float(s), 3)} for a, s in pp.items()}}
json.dump(out, open(S / "data/stage1_lean.json", "w"), indent=1)
print(json.dumps({k: v for k, v in out.items() if k != "per_pair"}, indent=1))
