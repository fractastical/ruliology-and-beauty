#!/usr/bin/env python3
"""Power simulation for the v2 matched-pair test (champion vs its own row-span scramble).

Model: P(choose champion) = logistic(b0 + u_participant + v_organism),
u ~ N(0, sd_p), v ~ N(0, sd_i). Every participant sees the same 40 organisms
(+ 6 flipped retests of matched pairs, which also count).

Decision rule (pre-registered): reject H0 (no preference) only if BOTH
  - by-participant one-sample t-test on proportions vs 0.5, and
  - by-organism one-sample t-test on proportions vs 0.5
are significant at alpha = 0.05 two-sided. This guards against generalizing
from a few strong organisms.

sd values are bracketed rather than estimated: the n=10 pilot's matched comparison used a
control that barely changed the image, so its variance is not informative. Retest agreement
in the pilot (median 7/8) is consistent with moderate participant noise.

Writes studies/rulioorganism_2afc_v2/power_simulation.csv.

`--calibrated` instead uses the variance estimated from the n=10 v2 check run
(Bayesian binomial GLMM, y ~ 1 + (1|participant) + (1|organism), fit_vb):
intercept 2.24 logits, sd_participant 2.48, sd_organism 0.40. It brackets the
intercept downward (shrinking the effect) and sd_participant upward, and writes
power_simulation_calibrated.csv.
"""
import csv, pathlib
import numpy as np
from scipy import stats

OUT = pathlib.Path(__file__).resolve().parent.parent / "studies" / "rulioorganism_2afc_v2"
N_ITEMS, N_RETEST, REPS, ALPHA = 40, 6, 2000, 0.05
rng = np.random.default_rng(20261210)


def power(p_mean, n, sd_p, sd_i, b0=None):
    if b0 is None:
        b0 = np.log(p_mean / (1 - p_mean))
    hits = 0
    for _ in range(REPS):
        u = rng.normal(0, sd_p, (n, 1))
        v = rng.normal(0, sd_i, (1, N_ITEMS))
        pr = 1 / (1 + np.exp(-(b0 + u + v)))
        y = rng.random((n, N_ITEMS)) < pr
        # retests: re-present the first N_RETEST organisms
        yr = rng.random((n, N_RETEST)) < pr[:, :N_RETEST]
        per_p = (y.sum(1) + yr.sum(1)) / (N_ITEMS + N_RETEST)
        per_i = y.mean(0)
        a = stats.ttest_1samp(per_p, 0.5).pvalue < ALPHA
        b = stats.ttest_1samp(per_i, 0.5).pvalue < ALPHA
        hits += a and b
    return hits / REPS


def main():
    rows = []
    for sd_p, sd_i in [(0.5, 0.5), (1.0, 0.5), (1.0, 1.0)]:
        for p in (0.55, 0.60, 0.65):
            for n in (20, 40, 60, 80, 100, 120):
                pw = power(p, n, sd_p, sd_i)
                rows.append({"sd_participant": sd_p, "sd_organism": sd_i, "p_choose_champion": p,
                             "n_participants": n, "power": round(float(pw), 3)})
                print(rows[-1])
    with open(OUT / "power_simulation.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


def calibrated():
    rows = []
    for b0 in (2.24, 1.5, 1.0, 0.5):
        for sd_p in (2.5, 3.5):
            for n in (20, 30, 40, 50, 60, 80):
                pw = power(None, n, sd_p, 0.4, b0=b0)
                rows.append({"intercept_logit": b0, "sd_participant": sd_p, "sd_organism": 0.4,
                             "n_participants": n, "power": round(float(pw), 3)})
                print(rows[-1])
    with open(OUT / "power_simulation_calibrated.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


if __name__ == "__main__":
    import sys
    calibrated() if "--calibrated" in sys.argv else main()
