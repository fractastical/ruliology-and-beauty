#!/usr/bin/env python3
"""Ingest a Prolific Task Builder export for the rulioorganism 2AFC beauty pilot.

Usage:
    python scripts/rulioorganism_2afc_ingest.py <export_dir> [--salt-file PATH]

<export_dir> is the unzipped batch-export-* folder from Prolific
(responses-by-submission.jsonl, batch.json).

Writes into studies/rulioorganism_2afc/data/:
    responses.csv        one row per participant x trial (pseudonymized)
    participants.csv     per-participant QC (catch, retest agreement, timing)
    regime_summary.csv   win rates and Bradley-Terry strengths per regime
    pairwise_regime.csv  regime x regime win counts (first showings only; retests excluded)
    batch.json           Prolific batch metadata (copied verbatim)

Prolific participant/submission IDs are replaced by salted SHA-256 pseudonyms.
The salt and the ID -> pseudonym map are written to
studies/rulioorganism_2afc/private/ which is git-ignored.
"""
import argparse, csv, hashlib, json, os, secrets, shutil, statistics, sys
from collections import defaultdict
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STUDY = OUT = PRIV = None  # set from --study
PAIR_KINDS = ("beauty", "matched", "cross")  # forced-choice beauty trials (v1: beauty; v2: matched, cross)


def ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def dump(name, recs):
    with open(os.path.join(OUT, name), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(recs[0])); w.writeheader(); w.writerows(recs)


def regime_tables(rows, parts):
    """pairwise_regime.csv and regime_summary.csv: included participants, FIRST SHOWINGS ONLY
    (retests are a consistency check and are not counted, matching the paper)."""
    inc = {p["participant"] for p in parts if str(p["include"]) == "True"}
    regimes = sorted({r[k] for r in rows for k in ("chosen_regime", "other_regime")} - {"catch_blank", ""})
    wins = defaultdict(int)
    for r in rows:
        if r["participant"] in inc and r["kind"] in PAIR_KINDS and r["chosen_regime"] != r["other_regime"]:
            wins[(r["chosen_regime"], r["other_regime"])] += 1
    pw = [{"winner": i, "loser": j, "count": wins[(i, j)]} for i in regimes for j in regimes if i != j]
    dump("pairwise_regime.csv", pw)

    # Bradley-Terry via MM (Hunter 2004), normalized to geometric mean 1
    s = {r: 1.0 for r in regimes}
    for _ in range(500):
        new = {}
        for i in regimes:
            W = sum(wins[(i, j)] for j in regimes if j != i)
            D = sum((wins[(i, j)] + wins[(j, i)]) / (s[i] + s[j]) for j in regimes if j != i)
            new[i] = W / D if D else s[i]
        g = statistics.geometric_mean([v for v in new.values() if v > 0])
        s = {k: v / g for k, v in new.items()}
    summ = []
    for i in regimes:
        W = sum(wins[(i, j)] for j in regimes if j != i)
        N = W + sum(wins[(j, i)] for j in regimes if j != i)
        summ.append({"regime": i, "wins": W, "comparisons": N,
                     "win_rate": round(W / N, 3) if N else "", "bt_strength": round(s[i], 3)})
    summ.sort(key=lambda d: -d["bt_strength"])
    dump("regime_summary.csv", summ)

    return summ


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("export_dir", nargs="?", help="omit with --tables-only")
    ap.add_argument("--tables-only", action="store_true",
                    help="rebuild the two regime tables from data/responses.csv and participants.csv")
    ap.add_argument("--study", default="rulioorganism_2afc", help="folder under studies/")
    ap.add_argument("--salt-file", default=None)
    a = ap.parse_args()
    global STUDY, OUT, PRIV
    STUDY = os.path.join(ROOT, "studies", a.study)
    OUT = os.path.join(STUDY, "data")
    PRIV = os.path.join(STUDY, "private")
    a.salt_file = a.salt_file or os.path.join(PRIV, "salt.txt")
    os.makedirs(OUT, exist_ok=True)
    if a.tables_only:
        rd = lambda n: list(csv.DictReader(open(os.path.join(OUT, n))))
        for d in regime_tables(rd("responses.csv"), rd("participants.csv")):
            print(d)
        return
    os.makedirs(PRIV, exist_ok=True)

    if os.path.exists(a.salt_file):
        salt = open(a.salt_file).read().strip()
    else:
        salt = secrets.token_hex(16)
        open(a.salt_file, "w").write(salt + "\n")

    def pseud(x):
        return hashlib.sha256((salt + x).encode()).hexdigest()[:12]

    key = {r["trial_id"]: r for r in csv.DictReader(open(os.path.join(STUDY, "trial_key.csv")))}
    regime_of = {p["plate_id"]: p["regime"] for p in json.load(open(os.path.join(STUDY, "plates_manifest.json")))}
    regime_of["catch_blank"] = "catch_blank"

    # retest trial -> original trial with swapped sides
    by_pair = {(r["left"], r["right"]): t for t, r in key.items() if r["kind"] in PAIR_KINDS}
    retest_of = {t: by_pair[(r["right"], r["left"])] for t, r in key.items() if r["kind"] == "retest"}

    shutil.copy(os.path.join(a.export_dir, "batch.json"), os.path.join(OUT, "batch.json"))

    subs = [json.loads(l) for l in open(os.path.join(a.export_dir, "responses-by-submission.jsonl"))]
    subs.sort(key=lambda s: s["created_at"])
    idmap, rows, parts = [], [], []
    for s in subs:
        pid = pseud(s["participant_id"])
        idmap.append({"pseudonym": pid, "prolific_participant_id": s["participant_id"],
                      "prolific_submission_id": s["submission_id"]})
        tasks = []
        for t in s["tasks"]:
            tid = t["data_points"][0]["metadata"]["trial_id"]
            resp = next(iter(t["responses"].values()))
            # per-task created_at is not in by-submission view; fall back to task order
            tasks.append((tid, resp["values"][0].lower(), t.get("created_at")))
        choice = {tid: c for tid, c, _ in tasks}
        for tid, c, _ in tasks:
            k = key[tid]
            chosen = k["left"] if c == "left" else k["right"]
            other = k["right"] if c == "left" else k["left"]
            rows.append({
                "participant": pid, "trial_id": tid, "order": int(k["order"]), "kind": k["kind"],
                "left": k["left"], "right": k["right"],
                "left_regime": regime_of[k["left"]], "right_regime": regime_of[k["right"]],
                "choice": c, "chosen_plate": chosen, "chosen_regime": regime_of[chosen],
                "other_regime": regime_of[other],
                "catch_correct": (c == k["expected"]) if k["kind"] == "catch" else "",
                "retest_of": retest_of.get(tid, ""),
            })
        catch = [choice[t] == key[t]["expected"] for t in key if key[t]["kind"] == "catch"]
        # consistent = chose the same plate both times (sides swapped => opposite side label)
        retest = [choice[t] != choice[o] for t, o in retest_of.items()]
        left_frac = sum(c == "left" for _, c, _ in tasks) / len(tasks)
        parts.append({"participant": pid, "n_trials": len(tasks),
                      "catch_correct": sum(catch), "catch_total": len(catch),
                      "retest_consistent": sum(retest), "retest_total": len(retest),
                      "left_fraction": round(left_frac, 3)})

    # timing per participant from the by-task view (each submission has created_at per task)
    times = defaultdict(list)
    for l in open(os.path.join(a.export_dir, "responses-by-task.jsonl")):
        t = json.loads(l)
        for s in t["submissions"]:
            times[s["participant_id"]].append(ts(s["created_at"]))
    for p, m in zip(parts, idmap):
        tt = sorted(times[m["prolific_participant_id"]])
        gaps = [(b - a_).total_seconds() for a_, b in zip(tt, tt[1:])]
        p["first_to_last_s"] = round((tt[-1] - tt[0]).total_seconds(), 1)
        p["median_intertrial_s"] = round(statistics.median(gaps), 2)
        p["n_intertrial_under_1s"] = sum(g < 1.0 for g in gaps)
        p["pass_catch"] = p["catch_correct"] == p["catch_total"]
        # brief: exclude if retest agreement < chance (0.5); 0.75 kept as a stricter sensitivity flag
        p["pass_retest"] = p["retest_consistent"] / p["retest_total"] >= 0.5
        p["retest_ge_75pct"] = p["retest_consistent"] / p["retest_total"] >= 0.75
        # prereg v2 rules 4-5 (also hold for all v1 participants)
        p["pass_speed"] = p["median_intertrial_s"] >= 1.5
        p["pass_side_bias"] = max(p["left_fraction"], 1 - p["left_fraction"]) < 0.9
        p["include"] = p["pass_catch"] and p["pass_retest"] and p["pass_speed"] and p["pass_side_bias"]

    with open(os.path.join(PRIV, "id_map.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(idmap[0])); w.writeheader(); w.writerows(idmap)


    dump("responses.csv", rows)
    dump("participants.csv", parts)

    summ = regime_tables(rows, parts)

    print(f"{len(parts)} participants, {len(inc)} included, {len(rows)} responses")
    for p in parts:
        print({k: p[k] for k in ("participant", "catch_correct", "retest_consistent", "left_fraction",
                                 "first_to_last_s", "median_intertrial_s", "include")})
    for d in summ:
        print(d)


if __name__ == "__main__":
    main()
