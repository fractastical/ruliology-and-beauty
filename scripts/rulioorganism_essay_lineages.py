#!/usr/bin/env python3
"""EXPLORATORY: two of the essay's claims about evolution, checked in our setting.

1. Side effects: selecting for lifetime also widens organisms, and selecting for width directly
   gives only somewhat wider ones. Run with the independent engine (shimmeringvoid/ruliobiology,
   commit 1197250), which implements the essay's loop and offers both fitness functions:
   N lineages each, 1000 mutation attempts (the essay's setting), lifetime cap 1500.
2. Conservation of development: once found, the first rows of an organism stop changing across
   later breakthroughs, because they read only a fixed subset of rule cases. Uses our Rust port's
   lineages (100 symmetric lineages, 2000 mutations, cap 1500, as in our sweep).

Run:  uv run --with ~/Documents/GitHub/external/ruliobiology --with numba --with scipy python scripts/rulioorganism_essay_lineages.py [N]
Writes studies/essay_themes/lineages.json
"""
import json, pathlib, subprocess, sys
import numpy as np
from scipy import stats
import ruliobiology.ca1d as sv

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "studies/essay_themes"; OUT.mkdir(parents=True, exist_ok=True)
RUST = ROOT / "ports/rulio-rs/target/release/rulio"
def main():
    N = int(sys.argv[1]) if len(sys.argv) > 1 else 60
    CAP = 1500
    res = {"engine_side_effects": "shimmeringvoid/ruliobiology 1197250", "n_per_arm": N, "steps": 1000, "cap": CAP}

    # ---- 1. side effects
    arms = {}
    for name, fit in [("lifetime", sv.fit_lifetime), ("width", sv.fit_width)]:
        runs = sv.evolve_many(N, steps=1000, seed=20261215 if name == "lifetime" else 20261216,
                              n_jobs=8, fitness=fit, max_steps=CAP)
        st = [sv.stats(r.rule, max_steps=CAP) for r in runs]
        arms[name] = {"lifetime": [int(s.lifetime) for s in st], "width": [int(s.width) for s in st]}
        arms[name]["median_lifetime"] = float(np.median(arms[name]["lifetime"]))
        arms[name]["median_width"] = float(np.median(arms[name]["width"]))
    res["side_effects"] = {k: {kk: v for kk, v in a.items() if kk.startswith("median")} for k, a in arms.items()}
    L, W = arms["lifetime"], arms["width"]
    res["side_effects"]["width_ratio_width_over_lifetime_arm"] = round(np.median(W["width"]) / max(1, np.median(L["width"])), 3)
    res["side_effects"]["mann_whitney_width_p"] = float(stats.mannwhitneyu(W["width"], L["width"]).pvalue)
    ok = [i for i, l in enumerate(L["lifetime"]) if l > 0]
    res["side_effects"]["lifetime_arm_spearman_lifetime_width"] = round(float(stats.spearmanr(
        [L["lifetime"][i] for i in ok], [L["width"][i] for i in ok]).statistic), 3)
    res["side_effects"]["raw"] = arms

    # ---- 2. conservation of development (Rust lineages)
    def rust(*a):
        return json.loads(subprocess.run([str(RUST), *map(str, a)], capture_output=True, text=True, check=True).stdout)

    def rows(genome, k):
        d = rust("develop", genome, k)
        # rows as (offset, cells); identical development up to row k <=> identical list
        return [(s["offset"], s["cells"]) for s in d["stages"][:k]], d["used_orbits"]

    cons = []
    for seed in range(1, 101):
        lin = rust("evolve", seed, 2000, CAP)
        bts = [b for b in lin["breakthroughs"] if b["fitness"] >= 1]
        final = bts[-1]["genome"]
        rec = {"seed": seed, "final_lifetime": lin["fitness"], "n_breakthroughs": len(bts) - 1}
        for k in (10, 30):
            fr, used = rows(final, k)
            rec[f"orbits_used_first_{k}"] = len(used)
            # earliest breakthrough from which the first k rows equal the final's, and stay so
            same = [rows(b["genome"], k)[0] == fr for b in bts]
            first = next(i for i in range(len(same)) if all(same[i:]))
            rec[f"first_{k}_fixed_from_breakthrough"] = first
            rec[f"first_{k}_fixed_share_of_breakthroughs"] = round((len(bts) - first) / len(bts), 3)
            rec[f"first_{k}_fixed_from_fitness"] = bts[first]["fitness"]
        cons.append(rec)
    long = [c for c in cons if c["final_lifetime"] >= 300]
    res["conservation"] = {"lineages": len(cons), "lineages_lifetime_ge_300": len(long), "orbits_total": 75}
    for k in (10, 30):
        res["conservation"][f"first_{k}"] = {
            "median_orbits_used": float(np.median([c[f"orbits_used_first_{k}"] for c in long])),
            "median_share_of_breakthroughs_already_fixed": float(np.median([c[f"first_{k}_fixed_share_of_breakthroughs"] for c in long])),
            "median_fitness_when_fixed": float(np.median([c[f"first_{k}_fixed_from_fitness"] for c in long])),
            "share_fixed_before_lifetime_100": round(float(np.mean([c[f"first_{k}_fixed_from_fitness"] < 100 for c in long])), 3)}
    res["conservation"]["per_lineage"] = cons
    json.dump(res, open(OUT / "lineages.json", "w"), indent=1)
    print(json.dumps({k: v for k, v in res.items() if k not in ("side_effects", "conservation")}, indent=1))
    print(json.dumps({k: v for k, v in res["side_effects"].items() if k != "raw"}, indent=1))
    print(json.dumps({k: v for k, v in res["conservation"].items() if k != "per_lineage"}, indent=1))


if __name__ == "__main__":
    main()
