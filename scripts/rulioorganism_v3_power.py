#!/usr/bin/env python3
# /// script
# requires-python = ">=3.13"
# dependencies = ["numpy==2.5.5", "scipy==1.18.1", "pillow==13.0.0"]
# ///
import json, numpy as np
from scipy import stats, optimize
from numpy.polynomial.hermite_e import hermegauss
x, w = hermegauss(60); w = w / w.sum()
def mean_share(mu, sr, sp): s = np.hypot(sr, sp); return float((w / (1 + np.exp(-(mu + s * x)))).sum())
def mu_for(share, sr, sp): return optimize.brentq(lambda m: mean_share(m, sr, sp) - share, -10, 10)
def power(share, sr, sp, N, m, P=100, reps=2000, seed=0):
    rng = np.random.default_rng(seed); mu = mu_for(share, sr, sp) if share != .5 else 0.0; hit_t = hit_s = 0
    for _ in range(reps):
        v = rng.normal(0, sp, P); u = rng.normal(0, sr, N)
        idx = np.argsort(rng.random((N, P)), 1)[:, :m]
        p = 1 / (1 + np.exp(-(mu + u[:, None] + v[idx]))); sh = (rng.random(p.shape) < p).mean(1)
        hit_t += stats.ttest_1samp(sh, .5).pvalue < .05
        up, dn = (sh > .5).sum(), (sh < .5).sum(); hit_s += stats.binomtest(up, up + dn).pvalue < .05
    return hit_t / reps, hit_s / reps
out = []
for sr in (1.5, 2.5, 3.5):
    for sp in (0.4, 0.8):
        for share in (.5, .55, .60, .65):
            for N in (60, 100, 150, 200, 300):
                for m in (20, 40):
                    pt, ps = power(share, sr, sp, N, m, reps=1000)
                    out.append(dict(rater_sd=sr, pattern_sd=sp, mean_share=share, N=N, m=m, power_t=pt, power_sign=ps))
json.dump(out, open(str(__import__("pathlib").Path(__file__).resolve().parent.parent / "studies/rulioorganism_2afc_v3/design/power_grid.json"), "w"), indent=0)
import collections
for sr in (1.5, 2.5, 3.5):
    for sp in (0.4, 0.8):
        print(f"\nrater SD {sr}, pattern SD {sp}  (t-test power; m=20 / m=40 trials per rater)")
        for share in (.5, .55, .60, .65):
            row = [f"{o['power_t']:.2f}/{[q for q in out if q['rater_sd']==sr and q['pattern_sd']==sp and q['mean_share']==share and q['N']==o['N'] and q['m']==40][0]['power_t']:.2f}"
                   for o in out if o['rater_sd']==sr and o['pattern_sd']==sp and o['mean_share']==share and o['m']==20]
            print(f"  share {share:.2f}: " + "  ".join(f"N={n}:{r}" for n, r in zip((60,100,150,200,300), row)))
