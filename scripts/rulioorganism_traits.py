#!/usr/bin/env python3
# /// script
# requires-python = ">=3.13"
# dependencies = ["numpy==2.5.5", "scipy==1.18.1", "pillow==13.0.0", "pandas", "statsmodels", "matplotlib"]
# ///
"""Which visible traits do people pick, and how does that compare with random choosing? EXPLORATORY.

Pools every forced choice from v2, v3 and the v4 pilot (included raters, test trials only).
For each trait and each choice we take the difference between the two forms (standardised within
study, because the displays differ). One trait at a time, a logistic model gives the effect; we
report it as "how often people pick the form that has 1 SD more of the trait".

Randomness baseline: the same models refitted on 1000 simulated sets of choices in which every
choice is a coin flip. The 95% band of those fits is what pure chance produces with this many
choices and these stimuli.

Output: studies/beauty_features/traits.json, traits.png, traits_examples.png
"""
import json, pathlib, sys, zlib
import numpy as np, pandas as pd, statsmodels.api as sm
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

ROOT = pathlib.Path(__file__).resolve().parent.parent
S = ROOT / "studies"; OUT = S / "beauty_features"


def feats(g):
    m = g > 0; h, w = g.shape; ink = g[m]
    widths = np.array([(np.ptp(np.nonzero(r)[0]) + 1) if r.any() else 0 for r in m])
    lab, n = ndimage.label(~m)
    border = set(np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    p = np.bincount(ink, minlength=5)[1:] / ink.size
    return {"log_aspect": np.log(h / w), "fill": m.mean(),
            "colour_entropy": float(-(p[p > 0] * np.log2(p[p > 0])).sum()),
            "complexity": len(zlib.compress(g.tobytes(), 9)) / (h * w),
            "texture_fineness": (np.mean(g[:, 1:] != g[:, :-1]) + np.mean(g[1:] != g[:-1])) / 2,
            "outline_jaggedness": np.mean(np.abs(np.diff(widths))) / w,
            "holes_per_1000": 1000 * sum(i not in border for i in range(1, n + 1)) / (h * w),
            "mirror_symmetry": np.mean(g == g[:, ::-1])}


# ---- v4 pilot: features from the cell grids (whole life), rebuilt with the stimulus script's own code
src = (ROOT / "scripts/rulioorganism_v4_pilot_stimuli.py").read_text()
ns = {"__file__": str(ROOT / "scripts/rulioorganism_v4_pilot_stimuli.py"), "__name__": "v4"}
exec(compile(src[:src.index("# ---- render")], "v4_stimuli", "exec"), ns)
v4 = pd.DataFrame([{"study": "v4", "plate": s["name"], **feats(s["g"])} for s in ns["champ"] + ns["used"]])
old = pd.read_csv(OUT / "plate_features.csv")
P = pd.concat([old, v4], ignore_index=True)
TRAITS = ["log_aspect", "fill", "colour_entropy", "complexity", "texture_fineness",
          "outline_jaggedness", "holes_per_1000", "mirror_symmetry"]
NAMES = {"log_aspect": "taller / narrower", "fill": "more filled in", "colour_entropy": "more mixed colours",
         "complexity": "more complex (less compressible)", "texture_fineness": "finer, busier texture",
         "outline_jaggedness": "more ragged outline", "holes_per_1000": "more holes / speckle",
         "mirror_symmetry": "more mirror-symmetric"}
Z = P.groupby("study")[TRAITS].transform(lambda x: (x - x.mean()) / x.std() if x.std() > 1e-9 else x * 0)
Z.index = pd.MultiIndex.from_frame(P[["study", "plate"]])

# ---- choices
def load(study, path, raters, okcol, kinds, kindcol="kind", sidecol="side"):
    d = pd.read_csv(S / path / "data/responses.csv")
    ok = set(pd.read_csv(S / path / raters).query("include")[okcol])
    rc = "participant" if "participant" in d else "rater"
    d = d[d[rc].isin(ok) & d[kindcol].isin(kinds)]
    side = d["choice"] if sidecol not in d else d[sidecol]
    return pd.DataFrame({"study": study, "rater": d[rc].values, "left": d.left.values, "right": d.right.values,
                         "y": (side.str.lower() == "left").astype(int).values})

C = pd.concat([load("v2", "rulioorganism_2afc_v2", "data/participants.csv", "participant", ["matched", "cross"]),
               load("v3", "rulioorganism_2afc_v3", "data/raters.csv", "rater", ["primary", "secondary"]),
               load("v4", "rulioorganism_v4_pilot", "data/raters.csv", "rater", ["evolution", "curation"])],
              ignore_index=True)
D = (Z.loc[list(zip(C.study, C.left))].values - Z.loc[list(zip(C.study, C.right))].values)
D = pd.DataFrame(D, columns=TRAITS)
groups = pd.factorize(C.rater)[0]


def coef(y, t, rows=None):
    rows = np.arange(len(C)) if rows is None else rows
    x = D[t].values[rows]; keep = np.abs(x) > 1e-12
    X = np.c_[x[keep], np.ones(keep.sum())]
    return sm.Logit(y[rows][keep], X).fit(disp=0, cov_type="cluster", cov_kwds={"groups": groups[rows][keep]})


pick = lambda b: 1 / (1 + np.exp(-b))          # P(pick the form 1 SD higher), side bias aside
rng = np.random.default_rng(20261213)
NSIM = 1000
res = {"n_choices": len(C), "n_raters": int(C.rater.nunique()), "by_study": C.study.value_counts().to_dict(),
       "null_sims": NSIM, "traits": {}}
for t in TRAITS:
    m = coef(C.y.values, t)
    b, se = m.params[0], m.bse[0]
    null = np.array([coef(rng.integers(0, 2, len(C)), t).params[0] for _ in range(NSIM)])
    per = {}
    for st in ["v2", "v3", "v4"]:
        rows = np.flatnonzero(C.study.values == st)
        if np.abs(D[t].values[rows]).max() > 1e-12:
            ms = coef(C.y.values, t, rows); per[st] = round(float(pick(ms.params[0])), 3)
    res["traits"][t] = dict(label=NAMES[t], pick_share=round(float(pick(b)), 4),
                            ci95=[round(float(pick(b - 1.96 * se)), 4), round(float(pick(b + 1.96 * se)), 4)],
                            random_band95=[round(float(pick(np.quantile(null, .025))), 4),
                                           round(float(pick(np.quantile(null, .975))), 4)],
                            p_vs_random=float((np.abs(null) >= abs(b)).mean()),
                            by_study=per)
json.dump(res, open(OUT / "traits.json", "w"), indent=1)

# ---- chart: share picking the form with more of each trait, against the random band
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
T = sorted(TRAITS, key=lambda t: res["traits"][t]["pick_share"])
fig, ax = plt.subplots(figsize=(7.2, 4.4))
for i, t in enumerate(T):
    r = res["traits"][t]
    ax.add_patch(plt.Rectangle((r["random_band95"][0] * 100, i - .32), (r["random_band95"][1] - r["random_band95"][0]) * 100,
                               .64, color="#d9d9d9", lw=0, zorder=1))
    col = "#2a5d9f" if r["p_vs_random"] < 0.05 else "#8a8a8a"
    ax.plot([r["ci95"][0] * 100, r["ci95"][1] * 100], [i, i], color=col, lw=2, zorder=2)
    ax.plot(r["pick_share"] * 100, i, "o", color=col, ms=8, zorder=3, mec="white", mew=2)
ax.axvline(50, color="#555", lw=1, zorder=0)
ax.set_yticks(range(len(T))); ax.set_yticklabels([NAMES[t] for t in T])
ax.set_xlabel("% of choices going to the form with more of the trait\n(per 1 SD difference; line = 95% CI)")
ax.set_title(f"What people pick vs chance ({len(C):,} choices, {C.rater.nunique()} raters, 3 studies)\n"
             "grey = range random coin-flip choosers give (95%); blue = beyond chance",
             fontsize=9.5, loc="left", x=-0.55)
ax.set_xlim(35, 65)
for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
ax.tick_params(axis="y", length=0)
fig.tight_layout(); fig.savefig(OUT / "traits.png", dpi=160)

# ---- examples: most and least chosen v4 organisms (win rate over all their pilot trials)
v4c = C[C.study == "v4"]
w = pd.concat([pd.DataFrame({"plate": v4c.left, "win": v4c.y}), pd.DataFrame({"plate": v4c.right, "win": 1 - v4c.y})])
wr = w.groupby("plate").win.agg(["mean", "count"]).query("count >= 8").sort_values("mean")
top, bot = list(wr.index[-5:][::-1]), list(wr.index[:5])
PL = S / "rulioorganism_v4_pilot/stimuli/plates"; tw, th = 160, 360
sheet = Image.new("RGB", (5 * (tw + 16) + 16, 2 * (th + 40) + 70), "white"); dr = ImageDraw.Draw(sheet)
try: f = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 15)
except OSError: f = ImageFont.load_default()
for row, (lab, items) in enumerate([("Most often chosen", top), ("Least often chosen", bot)]):
    y0 = 10 + row * (th + 70)
    dr.text((16, y0), lab, fill="black", font=f)
    for i, p in enumerate(items):
        im = Image.open(PL / f"{p}.png").convert("RGB").resize((tw, th), Image.LANCZOS)
        x = 16 + i * (tw + 16); sheet.paste(im, (x, y0 + 22)); dr.rectangle([x, y0 + 22, x + tw, y0 + 22 + th], outline="#ccc")
        dr.text((x, y0 + 26 + th), f"chosen {wr.loc[p, 'mean']:.0%} of {int(wr.loc[p, 'count'])}", fill="#333", font=f)
sheet.save(OUT / "traits_examples.png")
# the same ranking under random choosing: how extreme are the top and bottom 5 by chance alone?
cnt = wr["count"].values; sims_top, sims_bot = [], []
for _ in range(2000):
    m = np.sort(rng.binomial(cnt, 0.5) / cnt); sims_top.append(m[-5:].mean()); sims_bot.append(m[:5].mean())
res["examples"] = dict(top5_mean=round(float(wr["mean"][-5:].mean()), 3), bottom5_mean=round(float(wr["mean"][:5].mean()), 3),
                       random_top5_mean_95=[round(float(np.quantile(sims_top, q)), 3) for q in (.025, .975)],
                       random_bottom5_mean_95=[round(float(np.quantile(sims_bot, q)), 3) for q in (.025, .975)],
                       spread_sd=round(float(wr["mean"].std()), 3),
                       random_spread_sd_95=[round(float(np.quantile([np.std(rng.binomial(cnt, .5) / cnt, ddof=1) for _ in range(2000)], q)), 3) for q in (.025, .975)])
json.dump(res, open(OUT / "traits.json", "w"), indent=1)
print(res["examples"])
ex = P[P.study == "v4"].set_index("plate").loc[top + bot, TRAITS]
print(json.dumps({t: {k: v for k, v in r.items() if k != "label"} for t, r in res["traits"].items()}, indent=1))
print(ex.assign(group=["top"] * 5 + ["bottom"] * 5).groupby("group").mean().round(3).T)
