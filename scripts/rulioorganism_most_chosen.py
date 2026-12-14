#!/usr/bin/env python3
"""Which whole-life colour plates did raters choose most? Per-plate share of first-showing wins among
included raters, in the colour pilot and symmetry stages 1-2 (all shown whole lives in the same colours).
Writes studies/beauty_features/most_chosen.json. Descriptive only: few votes per plate."""
import csv, json, collections
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
STUDIES = {"colour_pilot": "studies/rulioorganism_v4_pilot", "symmetry_s1": "studies/rulioorganism_symmetry",
           "symmetry_s2": "studies/rulioorganism_symmetry/stage2_upright"}
out = []
for name, d in STUDIES.items():
    d = ROOT / d
    raters = {r["rater"]: r for r in csv.DictReader(open(d / "data/raters.csv"))}
    inc = {k for k, r in raters.items() if r.get("include", r.get("included", "1")) in ("1", "True", "true")}
    seen, win, n = set(), collections.Counter(), collections.Counter()
    for r in csv.DictReader(open(d / "data/responses.csv")):
        if r["rater"] not in inc or r["kind"] in ("catch", "retest") or "catch" in r["kind"]: continue
        key = (r["rater"], frozenset((r["left"], r["right"])))
        if key in seen: continue  # first showing only
        seen.add(key)
        for p in (r["left"], r["right"]):
            n[p] += 1; win[p] += r["chosen"] == p
    for p in n:
        out.append({"study": name, "plate": p, "png": str((d / "stimuli/plates" / f"{p}.png").relative_to(ROOT)),
                    "votes": n[p], "share": round(win[p] / n[p], 3)})
out.sort(key=lambda x: (-x["share"], -x["votes"]))
json.dump(out, open(ROOT / "studies/beauty_features/most_chosen.json", "w"), indent=1)
for x in out[:14]: print(x["study"], x["plate"], x["votes"], x["share"])
print(len(out), "plates")
