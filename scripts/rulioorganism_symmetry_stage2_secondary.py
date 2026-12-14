#!/usr/bin/env python3
# /// script
# requires-python = ">=3.13"
# dependencies = ["pandas", "scipy", "numpy"]
# ///
"""Amendment 2 secondary analyses: stage 2 vs stage 1, pooled, and per-pair width / drift checks."""
import json, pathlib
import numpy as np, pandas as pd
from scipy import stats
S = pathlib.Path(__file__).resolve().parent.parent / "studies/rulioorganism_symmetry"
U = S / "stage2_upright"
r1 = pd.read_csv(S / "data/raters.csv"); r2 = pd.read_csv(U / "data/raters.csv")
col = [c for c in r1.columns if "share" in c][0]
a, b = r1[r1.include][col], r2[r2.include][col]
w = stats.ttest_ind(b, a, equal_var=False)
pooled = pd.concat([a, b]); tp = stats.ttest_1samp(pooled, 0.5)
d = pd.read_csv(U / "data/responses.csv"); d = d[d.rater.isin(r2[r2.include].rater) & (d.kind == "symmetry")]   # first showings only
d["asym"] = [l if not l.startswith("sym_") else r for l, r in zip(d.left, d.right)]
pp = d.groupby("asym").sym_chosen.agg(["mean", "count"])
pairs = pd.read_csv(U / "stimuli/pairs.csv").set_index("asymmetric")
pp = pp.join(pairs[["W_ratio", "asym_drift_widths", "L_ratio"]])
rw = stats.spearmanr(np.log(pp.W_ratio), pp["mean"]); rd = stats.spearmanr(pp.asym_drift_widths, pp["mean"])
out = {"stage1": {"n": int(len(a)), "mean": round(float(a.mean()), 4)},
       "stage2": {"n": int(len(b)), "mean": round(float(b.mean()), 4)},
       "stage2_minus_stage1": {"diff": round(float(b.mean() - a.mean()), 4), "welch_t": round(float(w.statistic), 3), "p": round(float(w.pvalue), 4)},
       "pooled": {"n": int(len(pooled)), "mean": round(float(pooled.mean()), 4),
                  "ci95": [round(float(x), 4) for x in stats.t.interval(0.95, len(pooled) - 1, pooled.mean(), stats.sem(pooled))],
                  "p": float(tp.pvalue)},
       "pairs_rated": int(len(pp)), "pairs_symmetric_won": int((pp["mean"] > 0.5).sum()), "pairs_tied": int((pp["mean"] == 0.5).sum()),
       "width_check_spearman": {"rho": round(float(rw.statistic), 3), "p": round(float(rw.pvalue), 3)},
       "drift_check_spearman": {"rho": round(float(rd.statistic), 3), "p": round(float(rd.pvalue), 3)},
       "lowest_pairs": pp.sort_values("mean").head(5).round(3).reset_index().to_dict("records")}
json.dump(out, open(U / "data/secondary.json", "w"), indent=1)
print(json.dumps(out, indent=1))
