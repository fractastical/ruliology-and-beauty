# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "scipy", "pandas", "pillow", "statsmodels", "scikit-learn", "matplotlib"]
# ///
"""EXPLORATORY (not preregistered): which visible properties of a plate predict that raters choose it?

Pools every two-alternative choice from the v2 pilot and the v3 matched study (catch and retest
trials dropped; only raters who passed each study's planned exclusions). For each plate, the
features below are measured on the cell grid people actually saw (v2: 1 px per cell, v3: 2 px).
The choice model is a Bradley-Terry logistic regression on feature differences (left minus right),
with standard errors clustered by rater. Then: does "evolved" still predict choice once the
features are in the model?

Run from the repository root:  uv run scripts/rulioorganism_beauty_features.py
Writes studies/beauty_features/{plate_features.csv,results.json,coefficients.png}.
"""
import json, pathlib, zlib
import numpy as np, pandas as pd
from PIL import Image
from scipy import ndimage
import statsmodels.api as sm
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold

ROOT = pathlib.Path(__file__).resolve().parent.parent
S = ROOT / "studies"; OUT = S / "beauty_features"; OUT.mkdir(exist_ok=True)
GREYS = {255: 0, 189: 1, 140: 2, 85: 3, 30: 4}   # white = 0, then lightest to darkest

def grid(path, px):
    a = np.array(Image.open(path).convert("L"))[::px, ::px]
    g = np.vectorize(GREYS.get)(a).astype(np.uint8)
    ys, xs = np.nonzero(g)
    return g[ys.min():ys.max() + 1, xs.min():xs.max() + 1]

def features(g):
    m = g > 0; h, w = g.shape; ink = g[m]
    widths = np.array([(np.ptp(np.nonzero(r)[0]) + 1) if r.any() else 0 for r in m])
    lab, n = ndimage.label(~m)                      # white regions; drop those touching the border
    border = set(np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    holes = [i for i in range(1, n + 1) if i not in border]
    p = np.bincount(ink, minlength=5)[1:] / ink.size
    return {
        "height": h, "width": w,
        "log_aspect": np.log(h / w),
        "fill": m.mean(),                                        # ink share of bounding box
        "darkness": ink.mean() / 4,                              # mean grey level of ink
        "colour_entropy": float(-(p[p > 0] * np.log2(p[p > 0])).sum()),
        "complexity": len(zlib.compress(g.tobytes(), 9)) / (h * w),   # bytes per cell
        "texture_fineness": (np.mean(g[:, 1:] != g[:, :-1]) + np.mean(g[1:] != g[:-1])) / 2,
        "outline_jaggedness": np.mean(np.abs(np.diff(widths))) / w,
        "holes_per_1000": 1000 * len(holes) / (h * w),
        "mirror_symmetry": np.mean(g == g[:, ::-1]),
    }

EVOLVED = {"sym_long", "asym_long", "champion"}
rows = []
for d, px in [("rulioorganism_2afc_v2/plates", 1), ("rulioorganism_2afc_v3/stimuli_draft/plates", 2)]:
    for f in sorted((S / d).glob("*.png")):
        kind = f.stem.rsplit("_", 1)[0]
        rows.append({"study": "v2" if "v2" in d else "v3", "plate": f.stem, "type": kind,
                     "evolved": int(kind in EVOLVED), **features(grid(f, px))})
P = pd.DataFrame(rows); P.to_csv(OUT / "plate_features.csv", index=False)
FEATS = [c for c in P.columns if c not in ("study", "plate", "type", "evolved", "height", "width")]

# ---- choices
v2 = pd.read_csv(S / "rulioorganism_2afc_v2/data/responses.csv")
ok2 = set(pd.read_csv(S / "rulioorganism_2afc_v2/data/participants.csv").query("include").participant)
v2 = v2[v2.participant.isin(ok2) & v2.kind.isin(["matched", "cross"])]
v2 = pd.DataFrame({"study": "v2", "rater": v2.participant, "left": v2.left, "right": v2.right,
                   "y": (v2.choice == "left").astype(int)})
v3 = pd.read_csv(S / "rulioorganism_2afc_v3/data/responses.csv")
ok3 = set(pd.read_csv(S / "rulioorganism_2afc_v3/data/raters.csv").query("include").rater)
v3 = v3[v3.rater.isin(ok3) & v3.kind.isin(["primary", "secondary"])]
v3 = pd.DataFrame({"study": "v3", "rater": v3.rater, "left": v3.left, "right": v3.right,
                   "y": (v3.side == "left").astype(int)})
C = pd.concat([v2, v3], ignore_index=True)

F = P.set_index(["study", "plate"])
Z = (P[FEATS] - P[FEATS].mean()) / P[FEATS].std()           # standardise over all plates
Z.index = F.index; Z["evolved"] = P.evolved.values
L = Z.loc[list(zip(C.study, C.left))].reset_index(drop=True)
R = Z.loc[list(zip(C.study, C.right))].reset_index(drop=True)
D = L - R; D["side_left"] = 1.0                               # intercept = left-side bias

def fit(cols, data=None):
    data = C if data is None else data
    X = D.loc[data.index, cols]
    m = sm.Logit(data.y, X).fit(disp=0, cov_type="cluster", cov_kwds={"groups": pd.factorize(data.rater)[0]})
    return m

res = {"n_choices": len(C), "n_raters": int(C.rater.nunique()),
       "by_study": C.study.value_counts().to_dict(), "plates": len(P)}
uni = {}
for f in FEATS:
    m = fit([f, "side_left"])
    uni[f] = {"coef": m.params[f], "p": m.pvalues[f]}
res["one_feature_at_a_time"] = uni
mf = fit(FEATS + ["side_left"])
res["all_features"] = {f: {"coef": mf.params[f], "se": mf.bse[f], "p": mf.pvalues[f]} for f in FEATS}
me = fit(["evolved", "side_left"]); mfe = fit(FEATS + ["evolved", "side_left"])
res["evolved_alone"] = {"coef": me.params["evolved"], "p": me.pvalues["evolved"]}
res["evolved_given_features"] = {"coef": mfe.params["evolved"], "p": mfe.pvalues["evolved"]}
for st in ["v2", "v3"]:
    sub = C[C.study == st]
    fs = [f for f in FEATS if D.loc[sub.index, f].abs().max() > 1e-9]   # v3: every plate is mirror-symmetric
    m = fit(fs + ["side_left"], sub)
    res[f"all_features_{st}"] = {f: {"coef": m.params[f], "p": m.pvalues[f]} for f in fs}

# out-of-sample: train on some raters, predict choices of others
acc = []
for tr, te in GroupKFold(10).split(D, C.y, C.rater):
    lr = LogisticRegression(fit_intercept=False).fit(D.iloc[tr][FEATS + ["side_left"]], C.y.iloc[tr])
    acc.append(lr.score(D.iloc[te][FEATS + ["side_left"]], C.y.iloc[te]))
res["held_out_accuracy"] = {"mean": float(np.mean(acc)), "folds": [round(a, 3) for a in acc]}
# ceiling: how consistent are people at all? (v3 retest agreement)
json.dump(res, open(OUT / "results.json", "w"), indent=1, default=float)

import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
o = sorted(FEATS, key=lambda f: mf.params[f])
fig, ax = plt.subplots(figsize=(6, 4))
ax.errorbar([mf.params[f] for f in o], range(len(o)), xerr=[1.96 * mf.bse[f] for f in o],
            fmt="o", color="#2a5d9f", ms=5, capsize=0, lw=2)
ax.axvline(0, color="#999", lw=1); ax.set_yticks(range(len(o))); ax.set_yticklabels([f.replace("_", " ") for f in o])
ax.set_xlabel("effect on log-odds of being chosen, per SD\n(95% CI, clustered by rater)")
ax.set_title(f"What predicts choice (exploratory): {len(C)} choices, {C.rater.nunique()} raters", fontsize=10)
for s in ("top", "right"): ax.spines[s].set_visible(False)
fig.tight_layout(); fig.savefig(OUT / "coefficients.png", dpi=150)
print(json.dumps({k: res[k] for k in ["n_choices", "n_raters", "by_study", "evolved_alone", "evolved_given_features", "held_out_accuracy"]}, indent=1, default=float))
print(pd.DataFrame(res["all_features"]).T.round(3))
print(pd.DataFrame(uni).T.round(3))
print(P.groupby(["study", "type"])[FEATS].mean().round(3).T)
