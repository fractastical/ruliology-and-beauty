#!/usr/bin/env python3
# /// script
# requires-python = ">=3.13"
# dependencies = ["pandas", "scipy", "numpy"]
# ///
"""Amendment 3 secondary analyses for stage 3 (first showings only, included raters only):
share choosing the symmetric version in each direction, and the editing-bias estimate.
Usage: uv run scripts/rulioorganism_mirror_secondary.py [DATA_DIR] [TRIALS_DIR]"""
import json, pathlib, sys
import numpy as np, pandas as pd
from scipy import stats
ROOT = pathlib.Path(__file__).resolve().parent.parent; U = ROOT / "studies/rulioorganism_symmetry/stage3_mirror"
D = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else U / "data"; T = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else U / "trials"
r = pd.read_csv(D / "raters.csv"); d = pd.read_csv(D / "responses.csv")
key = pd.concat([pd.read_csv(f) for f in sorted(T.glob("list_*/trial_key.csv"))])[["trial_id", "direction"]]
d = d[(d.kind == "symmetry") & d.rater.isin(r[r.include].rater)].merge(key, on="trial_id")
d["sym_chosen"] = d.sym_chosen.astype(int)
per = d.pivot_table(index="rater", columns="direction", values="sym_chosen", aggfunc="mean")
def summ(x):
    t = stats.ttest_1samp(x, 0.5); ci = stats.t.interval(0.95, len(x) - 1, x.mean(), stats.sem(x))
    return {"n": int(len(x)), "mean": round(float(x.mean()), 4), "ci95": [round(float(c), 4) for c in ci], "p": float(t.pvalue)}
edit = (per["make_symmetric"] + (1 - per["break_symmetry"])) / 2
pp = d.assign(pair=[l if l.startswith("sym_") else rr for l, rr in zip(d.left, d.right)]).groupby(["direction", "pair"]).sym_chosen.mean()
out = {"make_symmetric": summ(per["make_symmetric"]), "break_symmetry": summ(per["break_symmetry"]),
       "edited_image_chosen": summ(edit),
       "pairs_symmetric_majority": {k: f"{int((g > 0.5).sum())}/{len(g)}" for k, g in pp.groupby(level=0)},
       "lowest_pair_share": {k: round(float(g.min()), 3) for k, g in pp.groupby(level=0)}}
json.dump(out, open(D / "secondary.json", "w"), indent=1); print(json.dumps(out, indent=1))
