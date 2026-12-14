#!/usr/bin/env python3
# /// script
# requires-python = ">=3.13"
# dependencies = ["numpy==2.5.5", "scipy==1.18.1", "pandas"]
# ///
"""Analysis for the symmetry check, as preregistered (studies/rulioorganism_symmetry/PREREGISTRATION.md).

Usage: uv run scripts/rulioorganism_symmetry_analysis.py [EXPORT_ROOT] [--out DIR] [--trials DIR]
Stage 2 (upright): EXPORT_ROOT=studies/rulioorganism_symmetry/stage2_upright/private
  --out studies/rulioorganism_symmetry/stage2_upright/data --trials studies/rulioorganism_symmetry/stage2_upright/trials
EXPORT_ROOT holds list_0X/batch-export-*/responses-by-task.jsonl (default: the git-ignored private/).
Writes responses.csv, raters.csv, results.json (pseudonymised) to --out (default data/).
"""
import argparse, csv, glob, hashlib, json, pathlib, secrets, statistics
from datetime import datetime
import numpy as np, pandas as pd
from scipy import stats

ROOT = pathlib.Path(__file__).resolve().parent.parent
S = ROOT / "studies" / "rulioorganism_symmetry"
ap = argparse.ArgumentParser(); ap.add_argument("export_root", nargs="?", default=str(S / "private"))
ap.add_argument("--out", default=str(S / "data"))
ap.add_argument("--trials", default=str(S / "trials"), help="folder with list_0X/trial_key.csv")
a = ap.parse_args()
EXP, OUT = pathlib.Path(a.export_root), pathlib.Path(a.out); OUT.mkdir(parents=True, exist_ok=True)
ts = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00"))
salt_f = EXP / "salt.txt"
if not salt_f.exists(): salt_f.write_text(secrets.token_hex(16))
SALT = salt_f.read_text().strip()
pseud = lambda pid: "s_" + hashlib.sha256((SALT + pid).encode()).hexdigest()[:10]

rows, idmap = [], {}
for lst in range(4):
    kf = pathlib.Path(a.trials) / f"list_{lst:02d}" / "trial_key.csv"
    if not kf.exists(): continue
    key = {r["trial_id"]: r for r in csv.DictReader(open(kf))}
    f = glob.glob(str(EXP / f"list_{lst:02d}" / "batch-export-*" / "responses-by-task.jsonl"))
    if not f: continue                                    # a list not yet collected
    assert len(f) == 1, f
    for line in open(f[0]):
        t = json.loads(line); tid = t["data_points"][0]["metadata"]["trial_id"]; k = key[tid]
        for sub in t["submissions"]:
            pid = sub["participant_id"]; r = pseud(pid); idmap[pid] = r
            side = list(sub["responses"].values())[0]["values"][0].lower()
            chosen = k["left"] if side == "left" else k["right"]
            rows.append(dict(rater=r, list=lst, trial_id=tid, order=int(k["order"]), kind=k["kind"], left=k["left"],
                             right=k["right"], side=side, chosen=chosen,
                             sym_chosen=int(chosen.startswith("sym_")) if k["kind"] != "catch" else "",
                             expected=k["expected"], t=sub["created_at"]))
with open(EXP / "id_map.csv", "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["participant_id", "rater"]); w.writerows(sorted(idmap.items()))
df = pd.DataFrame(rows).sort_values(["rater", "t"])
df.drop(columns=["t"]).assign(answer_index=df.groupby("rater").cumcount() + 1).to_csv(OUT / "responses.csv", index=False)

raters = []
for r, g in df.groupby("rater"):
    times = [ts(x) for x in g["t"]]; gaps = [(b - a_).total_seconds() for a_, b in zip(times, times[1:])]
    first = g[g.kind == "symmetry"]; incons = 0
    for rt in g[g.kind == "retest"].itertuples():
        o = first[((first.left == rt.left) & (first.right == rt.right)) | ((first.left == rt.right) & (first.right == rt.left))]
        assert len(o) == 1, (r, rt.trial_id); incons += int(o.iloc[0].chosen != rt.chosen)
    sides = first.side.tolist()
    raters.append(dict(rater=r, list=int(g.list.iloc[0]), n_answers=len(g), n_symmetry=len(first),
                       sym_share=first.sym_chosen.astype(int).mean(),
                       catch_ok=all(x.side == x.expected for x in g[g.kind == "catch"].itertuples()),
                       retests_inconsistent=incons, median_gap_s=round(statistics.median(gaps), 2),
                       side_max_share=round(max(sides.count("left"), sides.count("right")) / len(sides), 3),
                       total_s=round((times[-1] - times[0]).total_seconds(), 1)))
R = pd.DataFrame(raters)
R["ex_catch"] = ~R.catch_ok; R["ex_retest"] = R.retests_inconsistent == 2
R["ex_speed"] = R.median_gap_s < 1.0; R["ex_side"] = R.side_max_share > 0.90
R["include"] = ~(R.ex_catch | R.ex_retest | R.ex_speed | R.ex_side)
R.to_csv(OUT / "raters.csv", index=False)


def test(x):
    x = np.asarray(x, float); n = len(x); t = stats.ttest_1samp(x, 0.5)
    ci = stats.t.interval(0.95, n - 1, loc=x.mean(), scale=stats.sem(x)); d = x - 0.5; nz = d[d != 0]
    out = dict(n=n, mean=round(x.mean(), 4), sd=round(x.std(ddof=1), 4), ci95=[round(ci[0], 4), round(ci[1], 4)],
               t=round(float(t.statistic), 3), df=n - 1, p=float(t.pvalue), dz=round(d.mean() / x.std(ddof=1), 3),
               above=int((d > 0).sum()), at=int((d == 0).sum()), below=int((d < 0).sum()),
               wilcoxon_p=float(stats.wilcoxon(nz).pvalue) if len(nz) else None,
               sign_p=float(stats.binomtest(int((d > 0).sum()), int((d != 0).sum()), 0.5).pvalue) if len(nz) else None)
    out["verdict"] = ("H1 supported" if out["p"] < 0.05 and out["mean"] > 0.5 else
                      "no preference as large as 60/40" if 0.40 <= ci[0] and ci[1] <= 0.60 else "inconclusive")
    return out


inc = R[R.include]
d = df[(df.kind == "symmetry") & df.rater.isin(inc.rater)].copy()
d["pair"] = [l if l.startswith("sym_") else rr for l, rr in zip(d.left, d.right)]
per_pair = d.groupby("pair").sym_chosen.agg(lambda v: v.astype(int).mean())
res = dict(n_raters=len(R), n_included=len(inc),
           exclusions={c: int(R[c].sum()) for c in ["ex_catch", "ex_retest", "ex_speed", "ex_side"]},
           median_total_s=float(R.total_s.median()),
           primary=test(inc.sym_share), all_raters=test(R.sym_share),
           by_list={int(l): dict(n=len(g), mean=round(g.sym_share.mean(), 4)) for l, g in inc.groupby("list")},
           per_pair=dict(n=int(len(per_pair)), above_half=int((per_pair > .5).sum()), below_half=int((per_pair < .5).sum())))
json.dump(res, open(OUT / "results.json", "w"), indent=1)
print(json.dumps(res, indent=1))
