#!/usr/bin/env python3
"""H1 (matched champion vs its own row-span scramble) and H2/H3 (BT contrasts) for v2 data.

Reads studies/<study>/data/{responses,participants}.csv written by rulioorganism_2afc_ingest.py
and writes studies/<study>/data/h_tests.json. Follows PREREGISTRATION.md sections 3-4,
including H4 (preference types: exact binomial per participant over the 40 matched trials,
>= 27/40 champion-preferring, <= 13/40 scramble-preferring) and the H1 robustness checks.

First showings only: retests are used for the reliability check, never as extra choices.
Organisms are summarised descriptively only (every rater saw every organism, so an
organism-level test would not be independent). On check-run data (n = 10) every output is descriptive.
"""
import argparse, csv, json, pathlib
from collections import defaultdict
import numpy as np
from scipy import stats

ROOT = pathlib.Path(__file__).resolve().parent.parent
REG = ["sym_long", "scrambled", "asym_long", "class3"]  # short_lived is exploratory


def bt(wins, regs, iters=500):
    s = {r: 1.0 for r in regs}
    for _ in range(iters):
        new = {}
        for i in regs:
            W = sum(wins[(i, j)] for j in regs if j != i)
            D = sum((wins[(i, j)] + wins[(j, i)]) / (s[i] + s[j]) for j in regs if j != i)
            new[i] = (W + 0.5) / (D + 1.0 / s[i]) if D else s[i]  # weak prior keeps 0-win regimes finite
        g = np.exp(np.mean(np.log(list(new.values()))))
        s = {k: v / g for k, v in new.items()}
    return {k: float(np.log(v)) for k, v in s.items()}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--study", default="rulioorganism_2afc_v2")
    a = ap.parse_args()
    D = ROOT / "studies" / a.study / "data"
    parts = list(csv.DictReader(open(D / "participants.csv")))
    inc = {p["participant"] for p in parts if p["include"] == "True"}
    rows = [r for r in csv.DictReader(open(D / "responses.csv")) if r["participant"] in inc]

    # H1: the 40 matched trials only (first showings); organism index = plate suffix
    per_p, per_i = defaultdict(list), defaultdict(list)
    for r in rows:
        if r["kind"] == "matched" and {r["left_regime"], r["right_regime"]} == {"sym_long", "scrambled"}:
            champ = r["chosen_regime"] == "sym_long"
            per_p[r["participant"]].append(champ)
            per_i[r["chosen_plate"].split("_")[-1]].append(champ)
    pp = np.array([np.mean(v) for v in per_p.values()])
    pi = np.array([np.mean(v) for v in per_i.values()])
    tp = stats.ttest_1samp(pp, 0.5)
    rng = np.random.default_rng(0)
    boot = [rng.choice(pp, len(pp)).mean() for _ in range(2000)]
    h1 = {"trials": "matched first showings only", "champion_choices": int(sum(sum(v) for v in per_p.values())),
          "n_choices": int(sum(len(v) for v in per_p.values())),
          "n_participants": len(pp), "n_organisms": len(pi), "mean_p_champion": round(float(pp.mean()), 3),
          "ci95_participant_bootstrap": [round(float(x), 3) for x in np.percentile(boot, [2.5, 97.5])],
          "by_participant_t": round(float(tp.statistic), 2), "by_participant_p": float(tp.pvalue),
          "by_participant_wilcoxon_p": float(stats.wilcoxon(pp - 0.5).pvalue),
          # descriptive only: organisms are not independent of raters (every rater saw every organism)
          "organisms_chosen_more_often_than_not": int((pi > 0.5).sum()),
          "participants_above_half": int((pp > 0.5).sum()),
          "by_participant_p_below_05": bool(tp.pvalue < .05 and pp.mean() > .5)}

    # H1 robustness: sign test over participants (ties at 0.5 dropped)
    above, below = int((pp > 0.5).sum()), int((pp < 0.5).sum())
    h1["sign_test_p"] = float(stats.binomtest(above, above + below, 0.5).pvalue) if above + below else None

    # H4: preference types
    types = {}
    for pid, v in per_p.items():
        k, n = int(sum(v)), len(v)
        p_two = stats.binomtest(k, n, 0.5).pvalue
        types[pid] = "champion" if (p_two < .05 and k / n > .5) else "scramble" if (p_two < .05 and k / n < .5) else "indifferent"
    n_all = len(types)
    h4 = {"n_participants": n_all}
    for t in ("champion", "scramble", "indifferent"):
        c = sum(1 for x in types.values() if x == t)
        ci = stats.binomtest(c, n_all, 0.5).proportion_ci(method="wilson") if n_all else None
        h4[t] = {"count": c, "proportion": round(c / n_all, 3) if n_all else None,
                 "wilson95": [round(ci.low, 3), round(ci.high, 3)] if ci else None}
    # (no test within the champion-preferring subgroup: selecting raters on the outcome makes it circular)

    # H2/H3: BT on cross trials, bootstrap over participants
    cross = defaultdict(list)
    for r in rows:
        if r["kind"] == "cross" and r["chosen_regime"] in REG and r["other_regime"] in REG:
            cross[r["participant"]].append((r["chosen_regime"], r["other_regime"]))
    ids = sorted(cross)

    def fit(sample):
        w = defaultdict(int)
        for pid in sample:
            for c, o in cross[pid]:
                w[(c, o)] += 1
        return bt(w, REG)
    full = fit(ids)
    bs = [fit(rng.choice(ids, len(ids))) for _ in range(2000)]
    def contrast(x, y):
        d = [b[x] - b[y] for b in bs]
        lo, hi = np.percentile(d, [2.5, 97.5])
        return {"log_bt_diff": round(full[x] - full[y], 3), "ci95": [round(float(lo), 3), round(float(hi), 3)],
                "ci_excludes_zero": bool(lo > 0 or hi < 0)}
    out = {"status": "descriptive check-run analysis (n=10); not a hypothesis test", "H1_champion_vs_own_scramble": h1, "H2_sym_long_minus_class3": contrast("sym_long", "class3"),
           "H3_sym_long_minus_asym_long": contrast("sym_long", "asym_long"),
           "H4_preference_types": h4,
           "bt_log_strengths_cross_block": {k: round(v, 3) for k, v in full.items()},
           "n_included": len(inc), "n_total": len(parts)}
    (D / "h_tests.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
