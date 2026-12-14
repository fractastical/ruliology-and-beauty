#!/usr/bin/env python3
# /// script
# requires-python = ">=3.13"
# dependencies = ["numpy==2.5.5", "scipy==1.18.1", "pandas"]
# ///
"""Ingest and analyse the v4 pilot (colour, whole-life display). EXPLORATORY.

Follows studies/rulioorganism_v4_pilot/README.md: per-rater share choosing the champion (evolution)
and the curated champion (curation), mean and 95% CI, v3 exclusions, then the pre-written decision rule.

Input:  studies/rulioorganism_v4_pilot/private/list_0X/batch-export-*/responses-by-task.jsonl (git-ignored)
Output: studies/rulioorganism_v4_pilot/data/{responses.csv, raters.csv, results.json}  (pseudonymised)
"""
import csv, glob, hashlib, json, pathlib, secrets, statistics
from datetime import datetime
import numpy as np, pandas as pd
from scipy import stats

ROOT = pathlib.Path(__file__).resolve().parent.parent
S = ROOT / "studies" / "rulioorganism_v4_pilot"
PRIV, OUT = S / "private", S / "data"
OUT.mkdir(exist_ok=True)
ts = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00"))
salt_f = PRIV / "salt.txt"
if not salt_f.exists():
    salt_f.write_text(secrets.token_hex(16))
SALT = salt_f.read_text().strip()
pseud = lambda pid: "p_" + hashlib.sha256((SALT + pid).encode()).hexdigest()[:10]
group = {r["plate"]: r["group"] for r in csv.DictReader(open(S / "stimuli" / "manifest.csv"))}

rows, idmap = [], {}
for lst in range(4):
    key = {r["trial_id"]: r for r in csv.DictReader(open(S / "trials" / f"list_{lst:02d}" / "trial_key.csv"))}
    f = glob.glob(str(PRIV / f"list_{lst:02d}" / "batch-export-*" / "responses-by-task.jsonl"))
    assert len(f) == 1, f
    for line in open(f[0]):
        t = json.loads(line)
        tid = t["data_points"][0]["metadata"]["trial_id"]; k = key[tid]
        for sub in t["submissions"]:
            pid = sub["participant_id"]; r = pseud(pid); idmap[pid] = r
            side = list(sub["responses"].values())[0]["values"][0].lower()
            chosen = k["left"] if side == "left" else k["right"]
            if k["kind"] == "evolution":
                hit = int(chosen.startswith("champion"))
            elif k["kind"] == "curation":
                hit = int(group.get(chosen) == "curated")
            else:
                hit = ""
            rows.append(dict(rater=r, list=lst, trial_id=tid, order=int(k["order"]), kind=k["kind"],
                             left=k["left"], right=k["right"], side=side, chosen=chosen, hit=hit,
                             expected=k["expected"], t=sub["created_at"]))
with open(PRIV / "id_map.csv", "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["participant_id", "rater"]); w.writerows(sorted(idmap.items()))

df = pd.DataFrame(rows).sort_values(["rater", "t"])
df.drop(columns=["t"]).assign(answer_index=df.groupby("rater").cumcount() + 1).to_csv(OUT / "responses.csv", index=False)

raters = []
for r, g in df.groupby("rater"):
    times = [ts(x) for x in g["t"]]
    gaps = [(b - a).total_seconds() for a, b in zip(times, times[1:])]
    catch_ok = all(x.side == x.expected for x in g[g.kind == "catch"].itertuples())
    first = g[g.kind.isin(["evolution", "curation"])]
    incons = 0
    for rt in g[g.kind == "retest"].itertuples():
        o = first[((first.left == rt.left) & (first.right == rt.right)) | ((first.left == rt.right) & (first.right == rt.left))]
        assert len(o) == 1, (r, rt.trial_id)
        incons += int(o.iloc[0].chosen != rt.chosen)
    sides = first.side.tolist()
    raters.append(dict(rater=r, list=int(g.list.iloc[0]), n_answers=len(g),
                       evolution_share=g[g.kind == "evolution"].hit.astype(int).mean(),
                       curation_share=g[g.kind == "curation"].hit.astype(int).mean(),
                       catch_ok=catch_ok, retests_inconsistent=incons, median_gap_s=round(statistics.median(gaps), 2),
                       side_max_share=round(max(sides.count("left"), sides.count("right")) / len(sides), 3),
                       total_s=round((times[-1] - times[0]).total_seconds(), 1)))
R = pd.DataFrame(raters)
R["ex_catch"] = ~R.catch_ok
R["ex_retest"] = R.retests_inconsistent == 2
R["ex_speed"] = R.median_gap_s < 1.0
R["ex_side"] = R.side_max_share > 0.90
R["include"] = ~(R.ex_catch | R.ex_retest | R.ex_speed | R.ex_side)
R.to_csv(OUT / "raters.csv", index=False)


def summ(x):
    x = np.asarray(x, float); n = len(x)
    ci = stats.t.interval(0.95, n - 1, loc=x.mean(), scale=stats.sem(x))
    d = x - 0.5
    return dict(n=n, mean=round(x.mean(), 4), sd=round(x.std(ddof=1), 4), ci95=[round(ci[0], 4), round(ci[1], 4)],
                dz=round(d.mean() / x.std(ddof=1), 3), above=int((d > 0).sum()), at=int((d == 0).sum()),
                below=int((d < 0).sum()), p_descriptive=float(stats.ttest_1samp(x, 0.5).pvalue))


def per_item(kind, keep):
    d = df[(df.kind == kind) & df.rater.isin(keep)].copy()
    if kind == "evolution":
        d["item"] = [a if a.startswith("champion") else b for a, b in zip(d.left, d.right)]
    else:
        d["item"] = [a if group.get(a) == "curated" else b for a, b in zip(d.left, d.right)]
    s = d.groupby("item").hit.agg(lambda v: v.astype(int).mean())
    return dict(n_items=int(len(s)), items_above_half=int((s > 0.5).sum()), items_below_half=int((s < 0.5).sum()),
                item_share_mean=round(float(s.mean()), 4))


def analyse(keep):
    sub = R[R.rater.isin(keep)]
    return dict(evolution=summ(sub.evolution_share), curation=summ(sub.curation_share),
                by_list={int(l): dict(n=len(g), evolution=round(g.evolution_share.mean(), 4),
                                      curation=round(g.curation_share.mean(), 4)) for l, g in sub.groupby("list")},
                evolution_items=per_item("evolution", keep), curation_items=per_item("curation", keep))


inc = R[R.include].rater
res = dict(n_raters=len(R), n_included=int(R.include.sum()),
           exclusions={c: int(R[c].sum()) for c in ["ex_catch", "ex_retest", "ex_speed", "ex_side"]},
           median_total_s=float(R.total_s.median()),
           included=analyse(inc), all_raters=analyse(R.rater))
e = res["included"]["evolution"]["mean"]
res["decision_rule"] = ("evolution stays primary (share >= 0.56)" if e >= 0.56 else
                        "curation and display become primary (share < 0.53)" if e < 0.53 else
                        "between 0.53 and 0.56: rule leaves it open")
json.dump(res, open(OUT / "results.json", "w"), indent=1)
print(json.dumps(res, indent=1))
