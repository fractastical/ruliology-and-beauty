#!/usr/bin/env python3
# /// script
# requires-python = ">=3.13"
# dependencies = ["numpy==2.5.5", "matplotlib==3.11.2"]
# ///
"""Figures for the reanalysis. Run after rulioorganism_reanalysis.py (needs numpy, matplotlib)."""
import json, pathlib
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from delphi_style import C, apply_delphi_style
ROOT = pathlib.Path(__file__).resolve().parent.parent
D = json.loads((ROOT / "data/rulioorganism_reanalysis.json").read_text()); apply_delphi_style()
rng = np.random.default_rng(0)

def clean(ax):
    for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
    ax.tick_params(axis="y", length=0); ax.grid(axis="x"); ax.set_axisbelow(True)

def strips(ax, rows, jitter=.17, size=15):
    for i, (lab, v, col, note) in enumerate(rows):
        v = np.asarray(v, float)
        ax.scatter(v, i + rng.uniform(-jitter, jitter, v.size), s=size, color=col, alpha=.55, lw=.3, edgecolor=C["paper_2"], zorder=3)
        m = np.median(v); ax.plot([m, m], [i-.32, i+.32], color=C["ink"], lw=2, zorder=4)
        if note: ax.annotate(note, (1.01, i), xycoords=("axes fraction", "data"), va="center", fontsize=8.5, color=C["ink"])
    ax.set_yticks(range(len(rows)), [r[0] for r in rows], fontsize=8.8, color=C["ink"]); ax.set_ylim(len(rows)-.5, -.5); clean(ax)

A, G = C["accent"], C["ink_3"]
# ---- computational controls
fig, ax = plt.subplots(1, 2, figsize=(12.6, 4.5), gridspec_kw=dict(wspace=.8, left=.16, right=.89, top=.83, bottom=.15))
g = D["geometry_controls"]; keys = [("champions", "Symmetric champions", A), ("asymmetric_champions", "Asymmetric champions", G), ("champion_row_span_shuffle", "Champions, rows shuffled", G),
      ("champion_outline_filled_solid", "Champion outline, filled solid", G), ("alive_at_500_unscreened", "Random symmetric rules\nalive at step 500", G)]
ax[0].axvspan(.95, 1.35, color=C["grid"], alpha=.9, lw=0)
strips(ax[0], [(l, g[k]["alpha_values"], c, f"{100*g[k]['alpha_in_0.95_1.35']:.0f}% in band") for k, l, c in keys])
ax[0].set_xlabel(r"Spectral slope $\alpha$  (shaded: 0.95 to 1.35)"); ax[0].set_title("A. The spectral band does not single out champions", loc="left", fontsize=10.5, pad=10)
l = D["lifetime_controls"]; keys = [("symmetric_74_sites", "Symmetric\n74 entries, 2,000 mutations", A), ("asymmetric_124_sites", "Asymmetric\n124 entries, 2,000 mutations", G),
      ("asymmetric_124_sites_same_mutations_per_site", "Asymmetric\n124 entries, 3,351 mutations", G), ("random_grouping_74_sites", "Random grouping\n74 entries, 2,000 mutations", G)]
strips(ax[1], [(t, l[k]["values"], c, f"median {l[k]['median']:,.1f}".replace(".0", "")) for k, t, c in keys])
ax[1].set_xlabel("Final lifetime (steps)"); ax[1].set_title("B. Lifetime under four mutation schemes", loc="left", fontsize=10.5, pad=10)
fig.savefig(ROOT / "figures/rulioorganism_controls.png", dpi=200); plt.close(fig)

# ---- human data (p: Wilcoxon over raters, Holm-adjusted over all ten pairings of a pilot)
HP = {st: {(h["a"], h["b"]): h["holm_p_all_pairings"] for h in H} | {(h["b"], h["a"]): h["holm_p_all_pairings"] for h in H} for st, H in D["all_pairings"].items()}
fig, ax = plt.subplots(1, 2, figsize=(12.6, 5.2), gridspec_kw=dict(wspace=.8, left=.16, right=.89, top=.83, bottom=.15))
nm = {"sym_long": "champion", "asym_long": "asymmetric", "class3": "Class III", "scrambled": "micro-scramble", "short_lived": "short-lived*"}
rows = [(f"{nm[h['a']]} over {nm[h['b']]}".capitalize().replace("Class iii", "Class III").replace("class iii", "Class III"), [100*x for x in h["rater_share_a"]], A if h["a"] == "sym_long" else G,
         f"{h['wins_a']}–{h['wins_b']}  p = {HP['rulioorganism_2afc'][(h['a'], h['b'])]:.2g}") for h in D["human_v1"]["contrasts"]]
def rater(ax, rows):
    for i, (_, v, c, note) in enumerate(rows):
        seen = {}
        for x in sorted(v):
            k = seen.get(round(x), 0); seen[round(x)] = k + 1
            ax.scatter(x, i + (-1)**k * ((k + 1)//2) * .105, s=34, color=c, edgecolor=C["paper_2"], lw=.8, zorder=3)
        ax.annotate(note, (1.02, i), xycoords=("axes fraction", "data"), va="center", fontsize=8.5, color=C["ink"])
    ax.axvline(50, color=C["ink"], lw=1, ls="--"); ax.set_xlim(-4, 104); ax.set_yticks(range(len(rows)), [r[0] for r in rows], fontsize=8.8, color=C["ink"])
    ax.set_ylim(len(rows)-.4, -.6); clean(ax)
rater(ax[0], rows); ax[0].set_xlabel("Share of choices for the first-named type (%), one dot per rater"); ax[0].set_title("A. First pilot (wins; Holm-adjusted p)", loc="left", fontsize=10.5, pad=10)
v = D["human_v2"]; X = v["cross_contrasts"]; lab = {"class3": "Champion over Class III", "asym_long": "Champion over asymmetric", "scrambled": "Champion over another's\nrow-span scramble", "short_lived": "Champion over short-lived*"}
rows2 = [("Champion over its own\nrow-span scramble", [100*x for x in v["participant_rates"]], A, f"{v['wins']}–{v['n']-v['wins']}")]
rows2 += [(lab[h["b"]], [100*x for x in h["rater_share_a"]], A, f"{h['wins_a']}–{h['wins_b']}  p = {HP['rulioorganism_2afc_v2'][('sym_long', h['b'])]:.2g}")
          for h in [x for x in D["all_pairings"]["rulioorganism_2afc_v2"] if x["a"] == "sym_long" and x["b"] != "scrambled"] + [x for x in X if x["b"] == "scrambled"]]
rater(ax[1], rows2); ax[1].set_xlabel("Share of choices for the champion (%), one dot per rater"); ax[1].set_title("B. Second pilot (wins; Holm-adjusted p)", loc="left", fontsize=10.5, pad=10)
fig.savefig(ROOT / "figures/rulioorganism_human_pilots.png", dpi=200)
