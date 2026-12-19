#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy>=1.26", "scipy>=1.11"]
# ///
"""Recompute every human-data number in the paper's tables from the public response files, and check each
against the value printed in rulioorganism_aesthetics.tex.

    uv run scripts/reproduce_human_tables.py          (or: python3 scripts/reproduce_human_tables.py)

Reads only studies/*/data/responses.csv and raters.csv (pilots: participants.csv). Does not read any
results.json. Prints one line per number (paper value, recomputed value, OK or DIFF) and exits 1 on any DIFF.

Covered: the pilots' pairings table (both pilots, all ten pairings), the matched study (M1, M2), the colour
pilot (evolution, curation), the symmetry study (stages 1-3, per direction, edited image, pairs won), and the
exclusion counts. Inclusion uses each study's `include` column; catch and side-bias flags are recomputed from
the responses and checked against raters.csv. Speed flags rely on timestamps that are not public (the median
gap per rater is in raters.csv), so they are taken as given.
"""
import csv, pathlib, sys
from collections import defaultdict
import numpy as np
from scipy import stats

ROOT = pathlib.Path(__file__).resolve().parent.parent
S = ROOT / "studies"
ROWS = []

def rows(p): return list(csv.DictReader(open(p)))

def check(label, paper, value, tol):
    ok = abs(float(paper) - float(value)) <= tol
    ROWS.append(ok)
    print(f"{'OK  ' if ok else 'DIFF'}  {label:<62} paper {paper:<10} recomputed {value:.4g}")

def tstats(x):
    x = np.asarray(x, float); n = len(x); m = x.mean(); se = x.std(ddof=1) / np.sqrt(n)
    h = stats.t.ppf(.975, n - 1) * se; t = (m - .5) / se if se else float("inf")
    return dict(n=n, mean=m, lo=m - h, hi=m + h, t=t, p=2 * stats.t.sf(abs(t), n - 1),
                above=int((x > .5).sum()), at=int(np.isclose(x, .5).sum()), below=int((x < .5).sum()))

def included(path):
    return {r["rater"] for r in rows(path) if r["include"].strip().lower() in ("1", "true", "yes")}

def shares(resp, keep, kinds, col, pick=None):
    d = defaultdict(list)
    for r in resp:
        if r["rater"] in keep and r["kind"] in kinds and (pick is None or pick(r)):
            d[r["rater"]].append(int(r[col]))
    return {k: np.mean(v) for k, v in d.items()}

def recheck_flags(study, resp, raters):
    """Recompute each rater's catch answers, retest consistency and side bias from the responses, apply the
    planned exclusion rules (any catch wrong; both retests inconsistent; over 90% one side; median gap under 1 s,
    taken from raters.csv), and check the result against raters.csv's include column."""
    by = defaultdict(list)
    for r in resp: by[r["rater"]].append(r)
    bad = 0
    T = lambda v: str(v).strip().lower() in ("1", "true", "yes")
    for rr in raters:
        rs = by[rr["rater"]]
        catch_ok = all(r["side"] == r["expected"] for r in rs if r["kind"] == "catch")
        first = [r for r in rs if r["kind"] not in ("catch", "retest")]
        incons = 0
        for rt in (r for r in rs if r["kind"] == "retest"):
            orig = [r for r in first if {r["left"], r["right"]} == {rt["left"], rt["right"]}]
            incons += len(orig) == 1 and orig[0]["chosen"] != rt["chosen"]
        sides = [r["side"] for r in first]
        side = max(sides.count("left"), sides.count("right")) / len(sides)
        inc = catch_ok and incons < 2 and side <= .90 and not T(rr["ex_speed"])
        bad += (catch_ok != T(rr["catch_ok"])) or incons != int(rr["retests_inconsistent"]) \
               or abs(side - float(rr["side_max_share"])) > .001 or inc != T(rr["include"])
    check(f"{study}: raters whose recomputed flags or inclusion disagree", 0, bad, 0)
    return by

# ---------------------------------------------------------------- pilots: every pairing (Table tab:softlaunch)
def pilots():
    regs = ["sym_long", "class3", "scrambled", "asym_long", "short_lived"]
    paper = {  # (A wins, B wins, raters A/B/tie, Wilcoxon p, Holm p) as printed, first pilot then second
        "rulioorganism_2afc": [(64, 26, 8, 2, 0, .27, .54), (40, 40, 5, 4, 1, 1.0, 1.0), (63, 7, 9, 1, 0, .021, .15),
                               (47, 3, 10, 0, 0, .002, .020), (10, 50, 2, 8, 0, .039, .20), (72, 18, 9, 1, 0, .049, .20),
                               (73, 7, 9, 1, 0, .004, .031), (45, 5, 9, 1, 0, .021, .15), (28, 2, 10, 0, 0, .002, .020),
                               (49, 21, 7, 3, 0, .08, .25)],
        "rulioorganism_2afc_v2": [(30, 10, 8, 2, 0, .13, .38), (34, 6, 8, 0, 2, .008, .055), (38, 2, 9, 0, 1, .004, .035),
                                  (20, 0, 10, 0, 0, .002, .020), (15, 25, 1, 5, 4, .19, .38), (36, 4, 9, 0, 1, .004, .035),
                                  (16, 4, 7, 1, 2, .070, .28), (32, 8, 7, 2, 1, .016, .094), (17, 3, 7, 0, 3, .016, .094),
                                  (12, 8, 5, 3, 2, .73, .73)]}
    for study, kind in (("rulioorganism_2afc", "beauty"), ("rulioorganism_2afc_v2", "cross")):
        rs = [r for r in rows(S / study / "data/responses.csv") if r["kind"] == kind]
        H = []
        for i in range(5):
            for j in range(i + 1, 5):
                a, b = regs[i], regs[j]; d = defaultdict(lambda: [0, 0])
                for r in rs:
                    if {r["left_regime"], r["right_regime"]} == {a, b}: d[r["participant"]][r["chosen_regime"] != a] += 1
                f = np.round(np.array([x / (x + y) - .5 for x, y in d.values()]), 12)
                H.append(dict(a=a, b=b, wa=sum(x for x, _ in d.values()), wb=sum(y for _, y in d.values()),
                              ra=int((f > 0).sum()), rb=int((f < 0).sum()), rt=int((f == 0).sum()),
                              p=float(stats.wilcoxon(f).pvalue) if f.any() else 1.0))
        run = 0
        for k, j in enumerate(np.argsort([h["p"] for h in H])):
            run = max(run, min(1, H[j]["p"] * (len(H) - k))); H[j]["holm"] = run
        tag = "pilot 1" if study.endswith("2afc") else "pilot 2"
        for h, (wa, wb, ra, rb, rt, p, holm) in zip(H, paper[study]):
            name = f"{tag} {h['a']} vs {h['b']}"
            check(name + ": A wins", wa, h["wa"], 0); check(name + ": B wins", wb, h["wb"], 0)
            check(name + ": raters A/B/tie", f"{ra}{rb}{rt}", int(f"{h['ra']}{h['rb']}{h['rt']}"), 0)
            check(name + ": Wilcoxon p", p, h["p"], .006 if p < .1 else .006 + .01 * p)
            check(name + ": Holm p", holm, h["holm"], .006 if holm < .1 else .006 + .01 * holm)

# ---------------------------------------------------------------- matched study (Table tab:matched)
def matched():
    d = S / "rulioorganism_2afc_v3/data"; resp = rows(d / "responses.csv"); raters = rows(d / "raters.csv")
    resp = [dict(r, rater=r["rater"]) for r in resp]
    recheck_flags("matched", resp, raters); keep = included(d / "raters.csv")
    check("matched: raters recruited", 115, len(raters), 0); check("matched: raters included", 101, len(keep), 0)
    M1 = tstats(list(shares(resp, keep, {"primary"}, "champion_chosen").values()))
    M2 = tstats(list(shares(resp, keep, {"secondary"}, "champion_chosen").values()))
    p = sorted([M1["p"], M2["p"]]); holm = [min(1, 2 * p[0]), max(min(1, 2 * p[0]), p[1])]
    for name, m, vals in (("M1 champion vs unselected", M1, (.535, .505, .564, 2.32, .022, 48, 26, 27)),
                          ("M2 champion vs symmetric scramble", M2, (.552, .490, .615, 1.66, .100, 57, 4, 40))):
        for lab, pv, v, tol in zip(("mean", "CI low", "CI high", "t", "p", "raters >0.5", "raters =0.5", "raters <0.5"),
                                   vals, (m["mean"], m["lo"], m["hi"], m["t"], m["p"], m["above"], m["at"], m["below"]),
                                   (.0006, .0006, .0006, .006, .0006, 0, 0, 0)):
            check(f"matched {name}: {lab}", pv, v, tol)
    check("matched M1: Holm p", .044, holm[0] if M1["p"] <= M2["p"] else holm[1], .0006)

# ---------------------------------------------------------------- colour pilot
def colour():
    d = S / "rulioorganism_v4_pilot/data"; resp = rows(d / "responses.csv"); raters = rows(d / "raters.csv")
    recheck_flags("colour pilot", resp, raters); keep = included(d / "raters.csv")
    check("colour pilot: raters included", 36, len(keep), 0)
    ev = tstats(list(shares(resp, keep, {"evolution"}, "hit").values()))
    cu = tstats(list(shares(resp, keep, {"curation"}, "hit").values()))
    check("colour pilot evolution: share (%)", 47, 100 * ev["mean"], .5)
    check("colour pilot evolution: CI low (%)", 42, 100 * ev["lo"], .5)
    check("colour pilot evolution: CI high (%)", 52, 100 * ev["hi"], .5)
    check("colour pilot curation proxy: share (%)", 54, 100 * cu["mean"], .5)

# ---------------------------------------------------------------- symmetry study (Table tab:symmetry, stage 3)
def symmetry():
    st = {}
    for name, sub, n_paper in (("stage 1", "rulioorganism_symmetry", 8), ("stage 2", "rulioorganism_symmetry/stage2_upright", 19),
                               ("stage 3", "rulioorganism_symmetry/stage3_mirror", 18)):
        d = S / sub / "data"; resp = rows(d / "responses.csv"); raters = rows(d / "raters.csv")
        recheck_flags(f"symmetry {name}", resp, raters); keep = included(d / "raters.csv")
        check(f"symmetry {name}: raters included", n_paper, len(keep), 0)
        sh = shares(resp, keep, {"symmetry"}, "sym_chosen")
        pairs = defaultdict(list)
        for r in resp:
            if r["rater"] in keep and r["kind"] == "symmetry": pairs[frozenset((r["left"], r["right"]))].append(int(r["sym_chosen"]))
        st[name] = (resp, keep, sh, pairs)
    for name, vals in (("stage 1", (.919, .774, 1.06, 6.84, .0002, 7, 1, 0, 20)), ("stage 2", (.897, .799, .996, 8.44, 1e-7, 18, 0, 1, 40))):
        _, _, sh, pairs = st[name]; m = tstats(list(sh.values())); won = sum(np.mean(v) > .5 for v in pairs.values())
        for lab, pv, v, tol in zip(("share", "CI low", "CI high", "t", "p", "raters >0.5", "raters =0.5", "raters <0.5", "pairs won"),
                                   vals, (m["mean"], m["lo"], m["hi"], m["t"], m["p"], m["above"], m["at"], m["below"], won),
                                   (.0006, .0006, .006, .006, vals[4] * .5, 0, 0, 0, 0)):
            check(f"symmetry {name}: {lab}", pv, v, tol)
    both = tstats(list(st["stage 1"][2].values()) + list(st["stage 2"][2].values()))
    for lab, pv, v in (("share", .904, both["mean"]), ("CI low", .827, both["lo"]), ("CI high", .980, both["hi"])):
        check(f"symmetry stages 1+2 (descriptive): {lab}", pv, v, .0006)
    resp, keep, sh, pairs = st["stage 3"]; m = tstats(list(sh.values()))
    for lab, pv, v, tol in (("share (%)", 92.5, 100 * m["mean"], .05), ("CI low (%)", 85.6, 100 * m["lo"], .05),
                            ("CI high (%)", 99.4, 100 * m["hi"], .05), ("t(17)", 13.0, m["t"], .05),
                            ("p", 3e-10, m["p"], 1e-10), ("raters above one half", 18, m["above"], 0)):
        check(f"symmetry stage 3: {lab}", pv, v, tol)
    for direction, tag, pv in (("made symmetric", "sym_mirror", (95, 90, 100)), ("symmetry broken", "asym_shift", (90, 80, 100))):
        x = shares(resp, keep, {"symmetry"}, "sym_chosen", lambda r: tag in r["left"] + r["right"])
        d = tstats(list(x.values())); won = sum(np.mean(v) > .5 for k, v in pairs.items() if any(tag in p for p in k))
        check(f"symmetry stage 3 {direction}: share (%)", pv[0], 100 * d["mean"], .5)
        check(f"symmetry stage 3 {direction}: CI low (%)", pv[1], 100 * d["lo"], .5)
        check(f"symmetry stage 3 {direction}: CI high (%)", pv[2], min(100, 100 * d["hi"]), .5)
        check(f"symmetry stage 3 {direction}: pairs won", 20, won, 0)
    ed = defaultdict(list)
    for r in resp:
        if r["rater"] in keep and r["kind"] == "symmetry":
            ed[r["rater"]].append(int(r["chosen"].startswith(("sym_mirror", "asym_shift"))))
    e = tstats([np.mean(v) for v in ed.values()])
    check("symmetry stage 3: edited image chosen (%)", 52.5, 100 * e["mean"], .05)
    check("symmetry stage 3: edited image chosen, p", .20, e["p"], .006)

if __name__ == "__main__":
    pilots(); matched(); colour(); symmetry()
    bad = ROWS.count(False)
    print(f"\n{len(ROWS)} numbers checked, {bad} differ.")
    sys.exit(1 if bad else 0)
