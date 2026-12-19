#!/usr/bin/env python3
# /// script
# requires-python = ">=3.13"
# dependencies = ["numpy==2.5.5", "scipy==1.18.1", "pillow==13.0.0", "pandas", "statsmodels"]
# ///
"""EXPLORATORY: do the essay's own descriptors of form predict which plate raters chose?

Measures (on the cell grid each rater saw, as in rulioorganism_traits.py):
  visual_impact   the essay's "visual impact": width and compression size. Operationalised here as
                  z(log width) + z(log zlib-compressed bytes), standardised within study.
  boundary_fd     box-counting dimension of the silhouette boundary (each row filled between its
                  leftmost and rightmost ink cell); the essay reports roughly 1.3 for its shapes.
  heteroplexy     our proxy for "different kinds of structure at different scales": mean
                  Jensen-Shannon divergence between the distributions of 2x2 ink patterns at
                  successive majority-pooled scales (1, 2, 4, 8). Self-similar texture gives low
                  values, structure that changes with scale gives high ones. This is our
                  operationalisation, not the essay's.
Choices: v2, v3 and v4 pilot, included raters, test trials (as in rulioorganism_traits.py).
Model: one measure at a time, logistic on the within-study standardised difference, errors
clustered by rater; 500 coin-flip refits give the chance band. Also: champions vs unselected
controls on each measure, and correlations with the earlier traits.
Writes studies/essay_themes/measures.json and plate_measures.csv
"""
import json, pathlib, zlib
import numpy as np, pandas as pd, statsmodels.api as sm
from PIL import Image
from scipy import ndimage

ROOT = pathlib.Path(__file__).resolve().parent.parent
S = ROOT / "studies"; OUT = S / "essay_themes"; OUT.mkdir(parents=True, exist_ok=True)
GREYS = {255: 0, 189: 1, 140: 2, 85: 3, 30: 4}


def grid(path, px):
    a = np.array(Image.open(path).convert("L"))[::px, ::px]
    g = np.vectorize(GREYS.get)(a).astype(np.uint8)
    ys, xs = np.nonzero(g)
    return g[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def silhouette(m):
    s = np.zeros_like(m)
    for i, r in enumerate(m):
        nz = np.flatnonzero(r)
        if nz.size: s[i, nz[0]:nz[-1] + 1] = True
    return s


def box_dim(b):
    sizes = [s for s in (2, 4, 8, 16, 32) if s * 4 <= min(b.shape)]
    if len(sizes) < 3: return np.nan
    n = []
    for s in sizes:
        h, w = (b.shape[0] // s) * s, (b.shape[1] // s) * s
        n.append(b[:h, :w].reshape(h // s, s, w // s, s).any(axis=(1, 3)).sum())
    return float(-np.polyfit(np.log(sizes), np.log(n), 1)[0])


def pool(m):
    h, w = (m.shape[0] // 2) * 2, (m.shape[1] // 2) * 2
    return m[:h, :w].reshape(h // 2, 2, w // 2, 2).sum(axis=(1, 3)) >= 2


def patt(m):
    c = m[:-1, :-1] * 8 + m[:-1, 1:] * 4 + m[1:, :-1] * 2 + m[1:, 1:]
    p = np.bincount(c.ravel().astype(int), minlength=16).astype(float)
    return p / p.sum()


def js(p, q):
    mm = (p + q) / 2
    kl = lambda a, b: np.sum(a[a > 0] * np.log2(a[a > 0] / b[a > 0]))
    return (kl(p, mm) + kl(q, mm)) / 2


def heteroplexy(m):
    levels = [m]
    while len(levels) < 4 and min(levels[-1].shape) >= 16:
        levels.append(pool(levels[-1]))
    if len(levels) < 3: return np.nan
    d = [patt(x) for x in levels]
    return float(np.mean([js(d[i], d[i + 1]) for i in range(len(d) - 1)]))


def measures(g):
    m = g > 0; sil = silhouette(m)
    edge = sil & ~ndimage.binary_erosion(sil, border_value=0)
    return {"log_width": np.log(g.shape[1]), "log_compressed": np.log(len(zlib.compress(g.tobytes(), 9))),
            "boundary_fd": box_dim(edge), "heteroplexy": heteroplexy(m)}


rows = []
for d, px, st in [("rulioorganism_2afc_v2/plates", 1, "v2"), ("rulioorganism_2afc_v3/stimuli_draft/plates", 2, "v3")]:
    for f in sorted((S / d).glob("*.png")):
        rows.append({"study": st, "plate": f.stem, "type": f.stem.rsplit("_", 1)[0], **measures(grid(f, px))})
src = (ROOT / "scripts/rulioorganism_v4_pilot_stimuli.py").read_text()
ns = {"__file__": str(ROOT / "scripts/rulioorganism_v4_pilot_stimuli.py"), "__name__": "v4"}
exec(compile(src[:src.index("# ---- render")], "v4_stimuli", "exec"), ns)
for s in ns["champ"] + ns["used"]:
    rows.append({"study": "v4", "plate": s["name"], "type": s["name"].rsplit("_", 1)[0], **measures(s["g"])})
P = pd.DataFrame(rows)
z = lambda x: (x - x.mean()) / x.std()
P["visual_impact"] = P.groupby("study").log_width.transform(z) + P.groupby("study").log_compressed.transform(z)
P.to_csv(OUT / "plate_measures.csv", index=False)
M = ["visual_impact", "log_width", "log_compressed", "boundary_fd", "heteroplexy"]
NAMES = {"visual_impact": "essay's visual impact (wide + incompressible)", "log_width": "wider",
         "log_compressed": "larger compressed size", "boundary_fd": "rougher boundary (fractal dimension)",
         "heteroplexy": "more change of structure across scales (our heteroplexy proxy)"}
Z = P.groupby("study")[M].transform(lambda x: (x - x.mean()) / x.std() if x.std() > 1e-9 else x * 0).fillna(0)
Z.index = pd.MultiIndex.from_frame(P[["study", "plate"]])


def load(study, path, raters, okcol, kinds, sidecol="side"):
    d = pd.read_csv(S / path / "data/responses.csv")
    ok = set(pd.read_csv(S / path / raters).query("include")[okcol])
    rc = "participant" if "participant" in d else "rater"
    d = d[d[rc].isin(ok) & d["kind"].isin(kinds)]
    side = d["choice"] if sidecol not in d else d[sidecol]
    return pd.DataFrame({"study": study, "rater": d[rc].values, "left": d.left.values, "right": d.right.values,
                         "y": (side.str.lower() == "left").astype(int).values})


C = pd.concat([load("v2", "rulioorganism_2afc_v2", "data/participants.csv", "participant", ["matched", "cross"]),
               load("v3", "rulioorganism_2afc_v3", "data/raters.csv", "rater", ["primary", "secondary"]),
               load("v4", "rulioorganism_v4_pilot", "data/raters.csv", "rater", ["evolution", "curation"])],
              ignore_index=True)
D = pd.DataFrame(Z.loc[list(zip(C.study, C.left))].values - Z.loc[list(zip(C.study, C.right))].values, columns=M)
groups = pd.factorize(C.rater)[0]
pick = lambda b: 1 / (1 + np.exp(-b))


def coef(y, t, rows=None):
    rows = np.arange(len(C)) if rows is None else rows
    x = D[t].values[rows]; keep = np.abs(x) > 1e-12
    return sm.Logit(y[rows][keep], np.c_[x[keep], np.ones(keep.sum())]).fit(
        disp=0, cov_type="cluster", cov_kwds={"groups": groups[rows][keep]})


rng = np.random.default_rng(20261215)
res = {"n_choices": len(C), "n_raters": int(C.rater.nunique()), "measures": {}}
for t in M:
    m = coef(C.y.values, t); b, se = m.params[0], m.bse[0]
    null = np.array([coef(rng.integers(0, 2, len(C)), t).params[0] for _ in range(500)])
    per = {}
    for st in ["v2", "v3", "v4"]:
        r = np.flatnonzero(C.study.values == st); ms = coef(C.y.values, t, r)
        per[st] = {"pick_share": round(float(pick(ms.params[0])), 3),
                   "ci95": [round(float(pick(ms.params[0] - 1.96 * ms.bse[0])), 3), round(float(pick(ms.params[0] + 1.96 * ms.bse[0])), 3)]}
    res["measures"][t] = dict(label=NAMES[t], pick_share=round(float(pick(b)), 4),
                              ci95=[round(float(pick(b - 1.96 * se)), 4), round(float(pick(b + 1.96 * se)), 4)],
                              random_band95=[round(float(pick(np.quantile(null, q))), 4) for q in (.025, .975)],
                              p_vs_random=float((np.abs(null) >= abs(b)).mean()), by_study=per)

# champions vs their controls, per study (standardised mean difference)
grp = {"v3": ("champion", "unselected"), "v4": ("champion", "unselected"), "v2": ("sym_long", "class3")}
res["evolved_vs_control_smd"] = {}
for st, (a, c) in grp.items():
    q = P[P.study == st]; A, B = q[q.type == a], q[q.type == c]
    res["evolved_vs_control_smd"][f"{st}: {a} - {c}"] = {
        t: round(float((A[t].mean() - B[t].mean()) / np.sqrt((A[t].var() + B[t].var()) / 2)), 2) for t in M}
# the same, restricted to the evolution pairs raters actually saw (v3 primary, v4 evolution trials)
res["evolved_vs_control_smd_shown_pairs"] = {}
for st, study, kind in (("v3", "rulioorganism_2afc_v3", "primary"), ("v4", "rulioorganism_v4_pilot", "evolution")):
    Rr = pd.read_csv(S / study / "data/responses.csv"); Rr = Rr[Rr.kind == kind]
    pairs = {tuple(sorted(x)) for x in zip(Rr.left, Rr.right)}
    q = P[P.study == st].set_index("plate")
    A = q.loc[[x for pr in pairs for x in pr if x.startswith("champion")]]
    B = q.loc[[x for pr in pairs for x in pr if x.startswith("unselected")]]
    res["evolved_vs_control_smd_shown_pairs"][f"{st}: champion - unselected ({len(pairs)} pairs)"] = {
        t: round(float((A[t].mean() - B[t].mean()) / np.sqrt((A[t].var() + B[t].var()) / 2)), 3) for t in M}
res["boundary_fd_by_study"] = {st: {"median": round(float(q.boundary_fd.median()), 3),
                                    "iqr": [round(float(q.boundary_fd.quantile(.25)), 3), round(float(q.boundary_fd.quantile(.75)), 3)]}
                               for st, q in P.groupby("study")}
# overlap with earlier traits
T = pd.read_csv(S / "beauty_features/plate_features.csv")[["study", "plate", "complexity", "texture_fineness", "outline_jaggedness"]]
J = P.merge(T, on=["study", "plate"])
res["spearman_with_earlier_traits_v2v3"] = {t: {u: round(float(J[[t, u]].corr("spearman").iloc[0, 1]), 2)
                                                for u in ["complexity", "texture_fineness", "outline_jaggedness"]} for t in M}
json.dump(res, open(OUT / "measures.json", "w"), indent=1)
print(json.dumps(res, indent=1))
