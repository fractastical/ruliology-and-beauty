#!/usr/bin/env python3
# /// script
# requires-python = ">=3.13"
# dependencies = ["numpy==2.5.5", "scipy==1.18.1", "pillow==13.0.0"]
# ///
"""Power simulation for the v3 matched study. Rater is the unit; each rater gets a fresh random
draw of pairs from a pool, so a one-sample test on rater shares generalises over raters and pairs."""
import csv, json, sys, numpy as np
from collections import defaultdict
from scipy import stats, optimize
from numpy.polynomial.hermite_e import hermegauss
ROOT = str(__import__("pathlib").Path(__file__).resolve().parent.parent / "studies") + "/"
def counts(study, a, b, kinds):
    d = defaultdict(lambda: [0, 0])
    for r in csv.DictReader(open(ROOT + study + "/data/responses.csv")):
        if r["kind"] in kinds and {r["left_regime"], r["right_regime"]} == {a, b}:
            d[r["participant"]][0] += r["chosen_regime"] == a; d[r["participant"]][1] += 1
    return np.array(list(d.values()))
x, w = hermegauss(40); w = w / w.sum()
def fit(K):
    k, n = K[:, 0], K[:, 1]
    def nll(th):
        mu, ls = th; p = 1 / (1 + np.exp(-(mu + np.exp(ls) * x[None, :])))
        return -np.log((stats.binom.pmf(k[:, None], n[:, None], p) * w).sum(1)).sum()
    r = optimize.minimize(nll, [0.5, 0.0], method="Nelder-Mead"); return r.x[0], float(np.exp(r.x[1]))
est = {}
for name, st, a, b, kinds in [("v1 champion vs Class III", "rulioorganism_2afc", "sym_long", "class3", ("beauty",)),
                              ("v2 champion vs Class III", "rulioorganism_2afc_v2", "sym_long", "class3", ("cross",)),
                              ("v2 champion vs own row-span scramble", "rulioorganism_2afc_v2", "sym_long", "scrambled", ("matched",)),
                              ("v1 champion vs asymmetric", "rulioorganism_2afc", "sym_long", "asym_long", ("beauty",))]:
    K = counts(st, a, b, kinds); mu, sd = fit(K)
    est[name] = {"raters": len(K), "trials_per_rater": sorted(set(K[:, 1].tolist())), "choices": f"{K[:,0].sum()}-{(K[:,1]-K[:,0]).sum()}",
                 "mu_logit": round(mu, 2), "rater_sd_logit": round(sd, 2)}
print(json.dumps(est, indent=1))
