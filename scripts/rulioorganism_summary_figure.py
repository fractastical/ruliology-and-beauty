#!/usr/bin/env python3
# /// script
# requires-python = ">=3.13"
# dependencies = ["matplotlib"]
# ///
"""Paper figure: every factor tested, as the share of choices going to the form with the factor.
Reads only committed result files. Writes figures/rulioorganism_all_factors.png."""
import json, pathlib
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
R = pathlib.Path(__file__).resolve().parent.parent; S = R / "studies"
j = lambda p: json.load(open(S / p))
v3 = j("rulioorganism_2afc_v3/data/results.json"); v4 = j("rulioorganism_v4_pilot/data/results.json")["included"]
t = j("beauty_features/traits.json")["traits"]
s1 = j("rulioorganism_symmetry/data/results.json")["primary"]; s2 = j("rulioorganism_symmetry/stage2_upright/data/results.json")["primary"]; s3 = j("rulioorganism_symmetry/stage3_mirror/data/results.json")["primary"]
def v3c(name):
    v = v3["confirmatory"]["H1_champion_vs_unselected" if name == "M1" else "H2_champion_vs_symscramble"]
    return {"mean": v["mean"], "ci95": v["ci95"]}
rows = [("Evolution", None, None, None),
        ("Evolved vs. matched unselected, grey crop (n=101)", *([v3c("M1")["mean"]] + v3c("M1")["ci95"])),
        ("Evolved vs. lifetime-matched unselected, colour (n=36)", v4["evolution"]["mean"], *v4["evolution"]["ci95"]),
        ("Evolved vs. its symmetric scramble (n=101)", *([v3c("M2")["mean"]] + v3c("M2")["ci95"])),
        ("Curation", None, None, None),
        ("Wolfram-like picks vs. random champions (n=36)", v4["curation"]["mean"], *v4["curation"]["ci95"]),
        ("Image traits (per 1 SD, 147 raters)", None, None, None)]
for k in ["colour_entropy", "fill", "holes_per_1000", "texture_fineness", "complexity", "log_aspect", "outline_jaggedness"]:
    rows.append((t[k]["label"].capitalize(), t[k]["pick_share"], *t[k]["ci95"]))
rows += [("Symmetry", None, None, None),
         ("More mirror-symmetric, trait in the second pilot (n=10)", t["mirror_symmetry"]["pick_share"], *t["mirror_symmetry"]["ci95"]),
         ("Symmetric vs. asymmetric, stage 1 (n=8)", s1["mean"], s1["ci95"][0], min(1.0, s1["ci95"][1])),
         ("Symmetric vs. upright asymmetric, stage 2 (n=19)", s2["mean"], s2["ci95"][0], min(1.0, s2["ci95"][1])),
         ("Same organism, symmetric version under two edits, stage 3 (n=18)", s3["mean"], s3["ci95"][0], min(1.0, s3["ci95"][1]))]
fig, ax = plt.subplots(figsize=(8.2, 6.4)); y = 0; yt, yl = [], []
group = ""
for lab, m, lo, hi in rows:
    if m is None:
        group = lab
        ax.text(0.205, -y, lab, fontsize=10, fontweight="bold", va="center", ha="left", transform=ax.get_yaxis_transform()); y += 0.9; continue
    sym = group == "Symmetry"
    col = "#1f5fa8" if sym else "#6b6b6b"
    ax.plot([lo, hi], [-y, -y], color=col, lw=2, solid_capstyle="round")
    ax.plot(m, -y, "o", color=col, ms=7, mec="white", mew=1.5, zorder=3)
    yt.append(-y); yl.append(lab); y += 1
ax.axvline(0.5, color="#333", lw=1); ax.axvspan(0.4, 0.6, color="#eeeeee", zorder=0)
ax.set_yticks(yt, yl, fontsize=9); ax.set_xlim(0.3, 1.0); ax.set_ylim(-y + 0.4, 0.9)
ax.set_xlabel("Contrast rows: observed share of choices for the first-named form. Trait rows: modelled share per 1 SD (see caption)\n(dot = estimate, line = 95% CI; grey band = 40-60%)", fontsize=9)
for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
ax.tick_params(axis="y", length=0)
fig.tight_layout(); out = R / "figures/rulioorganism_all_factors.png"; fig.savefig(out, dpi=200, bbox_inches="tight", pad_inches=0.15); print(out)
