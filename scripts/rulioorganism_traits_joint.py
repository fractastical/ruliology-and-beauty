#!/usr/bin/env python3
# /// script
# requires-python = ">=3.13"
# dependencies = ["numpy==2.5.5", "scipy==1.18.1", "pillow==13.0.0", "pandas", "statsmodels", "matplotlib"]
# ///
"""Robustness check for the exploratory trait analysis (written after the data; not a planned test).

rulioorganism_traits.py fits one trait at a time with errors clustered by rater. Here, on the same choices and the
same standardised trait differences:
  - all eight traits enter one logistic model together (per study, and pooled with a side-bias term per study);
  - standard errors are clustered two ways, by rater and by pair of plates (each pair is shown to many raters);
  - Holm's correction is applied across the traits within each model.
A trait that does not vary in a study is left out of that study's model.

Output: studies/beauty_features/traits_joint.json
"""
import json, pathlib
import numpy as np, pandas as pd, statsmodels.api as sm

ROOT = pathlib.Path(__file__).resolve().parent.parent
src = (ROOT / "scripts/rulioorganism_traits.py").read_text()
ns = {"__file__": str(ROOT / "scripts/rulioorganism_traits.py"), "__name__": "traits"}
exec(compile(src[:src.index("def coef(")], "traits", "exec"), ns)          # same plates, traits and choices
C, D, TRAITS, NAMES = ns["C"], ns["D"], ns["TRAITS"], ns["NAMES"]
OUT = ROOT / "studies/beauty_features"
rater = pd.factorize(C.rater)[0]
pair = pd.factorize(pd.Series([C.study.values[i] + "|" + "|".join(sorted((C.left.values[i], C.right.values[i]))) for i in range(len(C))]))[0]
pick = lambda b: 1 / (1 + np.exp(-b))


def holm(p):
    p = np.asarray(p); o = np.argsort(p); out = np.empty_like(p); run = 0
    for k, j in enumerate(o):
        run = max(run, min(1, p[j] * (len(p) - k))); out[j] = run
    return out


def fit(rows, side_terms):
    X = D.iloc[rows]
    use = [t for t in TRAITS if X[t].std() > 1e-9]
    Xm = np.c_[X[use].values, side_terms[rows]]
    m = sm.Logit(C.y.values[rows], Xm).fit(disp=0, cov_type="cluster",
                                          cov_kwds={"groups": np.c_[rater[rows], pair[rows]]})
    b, se, p = m.params[:len(use)], m.bse[:len(use)], m.pvalues[:len(use)]
    ph = holm(p)
    corr = np.corrcoef(X[use].values.T)
    return {"n_choices": int(len(rows)), "n_raters": int(len(set(rater[rows]))), "n_pairs": int(len(set(pair[rows]))),
            "max_abs_correlation_between_traits": round(float(np.max(np.abs(corr - np.eye(len(use))))), 3),
            "traits": {t: {"label": NAMES[t], "pick_share": round(float(pick(b[i])), 4),
                           "ci95": [round(float(pick(b[i] - 1.96 * se[i])), 4), round(float(pick(b[i] + 1.96 * se[i])), 4)],
                           "p": float(p[i]), "p_holm": float(ph[i])} for i, t in enumerate(use)}}


res = {"status": "robustness check written after the data; exploratory, not a planned test", "models": {}}
for st in ["v2", "v3", "v4"]:
    rows = np.flatnonzero(C.study.values == st)
    res["models"][st] = fit(rows, np.ones((len(C), 1)))
side = pd.get_dummies(C.study).values.astype(float)                       # one side-bias term per study
res["models"]["pooled"] = fit(np.arange(len(C)), side)
json.dump(res, open(OUT / "traits_joint.json", "w"), indent=1)
for k, v in res["models"].items():
    print(f"== {k}: {v['n_choices']} choices, {v['n_raters']} raters, {v['n_pairs']} pairs, max |r| {v['max_abs_correlation_between_traits']}")
    for t, x in v["traits"].items():
        print(f"   {x['label']:<34} {x['pick_share']:.3f}  [{x['ci95'][0]:.3f}, {x['ci95'][1]:.3f}]  p={x['p']:.3g}  Holm={x['p_holm']:.3g}")
