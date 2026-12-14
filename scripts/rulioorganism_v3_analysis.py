#!/usr/bin/env python3
# /// script
# requires-python = ">=3.13"
# dependencies = ["numpy==2.5.5", "scipy==1.18.1", "pandas", "statsmodels"]
# ///
"""Ingest and analyse the rulioorganism v3 part-1 study (champion vs matched unselected rule).

Follows studies/rulioorganism_2afc_v3/PREREGISTRATION.md sections 5-6.

Input:  studies/rulioorganism_2afc_v3/private/export_list_0X/batch-export-*/responses-by-task.jsonl
        (git-ignored; contains Prolific IDs) and trials/list_0X/trial_key.csv
Output: studies/rulioorganism_2afc_v3/data/responses.csv     one row per rater x trial (pseudonymised)
        studies/rulioorganism_2afc_v3/data/raters.csv        per-rater shares and exclusion flags
        studies/rulioorganism_2afc_v3/data/results.json      confirmatory + robustness results
Pseudonyms are salted SHA-256; the salt and ID map stay in private/.
"""
import csv, glob, hashlib, json, os, pathlib, secrets, statistics
from collections import defaultdict
from datetime import datetime
import numpy as np
import pandas as pd
from scipy import stats

ROOT = pathlib.Path(__file__).resolve().parent.parent
S = ROOT / "studies" / "rulioorganism_2afc_v3"
PRIV, OUT = S / "private", S / "data"
OUT.mkdir(exist_ok=True)


def ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


salt_f = PRIV / "salt.txt"
if not salt_f.exists():
    salt_f.write_text(secrets.token_hex(16))
SALT = salt_f.read_text().strip()
pseud = lambda pid: "r_" + hashlib.sha256((SALT + pid).encode()).hexdigest()[:10]

dist = {r["champion"]: float(r["distance"]) for r in csv.DictReader(open(S / "stimuli_draft" / "pairs.csv"))
        if r["control"].startswith("unselected")}

rows, idmap = [], {}
for lst in range(4):
    key = {r["trial_id"]: r for r in csv.DictReader(open(S / "trials" / f"list_{lst:02d}" / "trial_key.csv"))}
    f = glob.glob(str(PRIV / f"export_list_{lst:02d}" / "batch-export-*" / "responses-by-task.jsonl"))
    assert len(f) == 1, f
    for line in open(f[0]):
        t = json.loads(line)
        tid = t["data_points"][0]["metadata"]["trial_id"]
        k = key[tid]
        for sub in t["submissions"]:
            pid = sub["participant_id"]
            r = pseud(pid); idmap[pid] = r
            side = list(sub["responses"].values())[0]["values"][0].lower()
            chosen = k["left"] if side == "left" else k["right"]
            rows.append(dict(rater=r, list=lst, trial_id=tid, order=int(k["order"]), kind=k["kind"],
                             left=k["left"], right=k["right"], side=side, chosen=chosen,
                             champion_chosen=int(chosen.startswith("champion")) if k["kind"] != "catch" else "",
                             expected=k["expected"], t=sub["created_at"]))

with open(PRIV / "id_map.csv", "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["participant_id", "rater"]); w.writerows(sorted(idmap.items()))

df = pd.DataFrame(rows).sort_values(["rater", "t"])
df.drop(columns=["t"]).assign(answer_index=df.groupby("rater").cumcount() + 1).to_csv(OUT / "responses.csv", index=False)

raters = []
for r, g in df.groupby("rater"):
    g = g.sort_values("t")
    times = [ts(x) for x in g["t"]]
    gaps = [(b - a).total_seconds() for a, b in zip(times, times[1:])]
    cat = g[g.kind == "catch"]
    catch_ok = all(row.side == row.expected for row in cat.itertuples())
    # retest consistency: same stimulus chosen as at the first showing of the same pair
    first = g[g.kind.isin(["primary", "secondary"])]
    incons = 0
    for rt in g[g.kind == "retest"].itertuples():
        orig = first[((first.left == rt.left) & (first.right == rt.right)) | ((first.left == rt.right) & (first.right == rt.left))]
        assert len(orig) == 1, (r, rt.trial_id)
        incons += int(orig.iloc[0].chosen != rt.chosen)
    sides = first.side.tolist()
    side_max = max(sides.count("left"), sides.count("right")) / len(sides)
    p = g[g.kind == "primary"]; s = g[g.kind == "secondary"]
    raters.append(dict(rater=r, list=int(g.list.iloc[0]), n_answers=len(g),
                       h1_share=p.champion_chosen.astype(int).mean(), h2_share=s.champion_chosen.astype(int).mean(),
                       catch_ok=catch_ok, retests_inconsistent=incons, median_gap_s=round(statistics.median(gaps), 2),
                       side_max_share=round(side_max, 3), total_s=round((times[-1] - times[0]).total_seconds(), 1)))
R = pd.DataFrame(raters)
R["ex_catch"] = ~R.catch_ok
R["ex_retest"] = R.retests_inconsistent == 2
R["ex_speed"] = R.median_gap_s < 1.0
R["ex_side"] = R.side_max_share > 0.90
R["include"] = ~(R.ex_catch | R.ex_retest | R.ex_speed | R.ex_side)
R.to_csv(OUT / "raters.csv", index=False)


def share_test(x):
    x = np.asarray(x, float); n = len(x)
    t = stats.ttest_1samp(x, 0.5)
    ci = stats.t.interval(0.95, n - 1, loc=x.mean(), scale=stats.sem(x))
    d = x - 0.5; nz = d[d != 0]
    wil = stats.wilcoxon(nz) if len(nz) else None
    sign = stats.binomtest(int((d > 0).sum()), int((d != 0).sum()), 0.5)
    return dict(n=n, mean=round(x.mean(), 4), sd=round(x.std(ddof=1), 4), ci95=[round(ci[0], 4), round(ci[1], 4)],
                t=round(float(t.statistic), 3), df=n - 1, p=float(t.pvalue), dz=round((x.mean() - 0.5) / x.std(ddof=1), 3),
                above=int((d > 0).sum()), at=int((d == 0).sum()), below=int((d < 0).sum()),
                wilcoxon_p=float(wil.pvalue) if wil else None, sign_p=float(sign.pvalue),
                ci_within_0p40_0p60=bool(0.40 <= ci[0] and ci[1] <= 0.60))


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i]); adj = [0.0] * len(ps); run = 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, (len(ps) - rank) * ps[i])); adj[i] = run
    return adj


def mixed(kind, keep):
    """Logistic model, crossed random intercepts for rater and champion (variational Bayes approximation)."""
    from statsmodels.genmod.bayes_mixed_glm import BinomialBayesMixedGLM
    d = df[(df.kind == kind) & df.rater.isin(keep)].copy()
    d["y"] = d.champion_chosen.astype(int)
    d["champ"] = [l if l.startswith("champion") else rr for l, rr in zip(d.left, d.right)]
    m = BinomialBayesMixedGLM.from_formula("y ~ 1", {"rater": "0 + C(rater)", "champ": "0 + C(champ)"}, d).fit_vb()
    b, se = float(m.fe_mean[0]), float(m.fe_sd[0])
    return dict(intercept_logit=round(b, 3), sd=round(se, 3), approx_95=[round(b - 1.96 * se, 3), round(b + 1.96 * se, 3)],
                share_at_intercept=round(1 / (1 + np.exp(-b)), 4), method="statsmodels BinomialBayesMixedGLM fit_vb")


def analyse(keep):
    sub = R[R.rater.isin(keep)]
    h1, h2 = share_test(sub.h1_share), share_test(sub.h2_share)
    h1["p_holm"], h2["p_holm"] = holm([h1["p"], h2["p"]])
    out = dict(H1_champion_vs_unselected=h1, H2_champion_vs_symscramble=h2)
    out["by_list"] = {int(l): dict(n=len(g), h1=round(g.h1_share.mean(), 4), h2=round(g.h2_share.mean(), 4))
                      for l, g in sub.groupby("list")}
    out["mixed_H1"] = mixed("primary", keep); out["mixed_H2"] = mixed("secondary", keep)
    # (d) H1 vs match distance: per-champion share across raters, Spearman with pair distance
    d = df[(df.kind == "primary") & df.rater.isin(keep)].copy()
    d["champ"] = [l if l.startswith("champion") else rr for l, rr in zip(d.left, d.right)]
    per = d.groupby("champ").champion_chosen.apply(lambda s: s.astype(int).mean())
    rho = stats.spearmanr(per.values, [dist[c] for c in per.index])
    out["H1_vs_match_distance"] = dict(n_champions=len(per), spearman_rho=round(float(rho.statistic), 3), p=float(rho.pvalue))
    return out


res = dict(
    recruited=len(R),
    exclusions=dict(catch=int(R.ex_catch.sum()), both_retests_inconsistent=int(R.ex_retest.sum()),
                    median_gap_under_1s=int(R.ex_speed.sum()), side_over_90pct=int(R.ex_side.sum()),
                    any=int((~R.include).sum())),
    included=int(R.include.sum()),
    median_total_s=float(R.total_s.median()),
    confirmatory=analyse(set(R.rater[R.include])),
    sensitivity_everyone=analyse(set(R.rater)),
)
json.dump(res, open(OUT / "results.json", "w"), indent=1)
print(json.dumps(res, indent=1))
