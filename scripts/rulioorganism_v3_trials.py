#!/usr/bin/env python3
# /// script
# requires-python = ">=3.13"
# dependencies = ["numpy==2.5.5", "pillow==13.0.0"]
# ///
"""Trial lists for the v3 part-1 study (design stage; nothing launched).

Each list is one Prolific Task Builder batch. Raters are spread evenly over K lists, so the pairs a
rater sees are a random draw from the pool rather than one shared set.

Per list (default 24 trials, about 3 minutes including the consent screen):
  10 primary    champion vs its matched unselected long-lived rule (pairs.csv), 10 different champions
  10 secondary  champion vs its own symmetric scramble, 10 further champions (no champion in both blocks)
   2 retests    1 primary + 1 secondary trial from the first half shown again, sides swapped, in the second half
   2 catch      blank plate vs a pattern; the pattern is the expected choice
Sides are balanced within each block (5/5); order is shuffled per list.

Usage: uv run scripts/rulioorganism_v3_trials.py [--lists 4] [--per-block 10] [--retests 2]
Writes studies/rulioorganism_2afc_v3/trials/list_XX/{trial_key.csv, taskbuilder_dataset.json}
(the JSON embeds the images; it is rebuilt from the plates and is not committed).
"""
import argparse, base64, csv, hashlib, io, json, pathlib
import numpy as np
from PIL import Image, ImageDraw

ROOT = pathlib.Path(__file__).resolve().parent.parent
STIM = ROOT / "studies/rulioorganism_2afc_v3/stimuli_draft"
OUT = ROOT / "studies/rulioorganism_2afc_v3/trials"
SEED, CANVAS, GAP = 20261213, 640, 48


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--lists", type=int, default=4); ap.add_argument("--per-block", type=int, default=10)
    ap.add_argument("--retests", type=int, default=2); a = ap.parse_args(); N_BLOCK, N_RETEST = a.per_block, a.retests
    pairs = list(csv.DictReader(open(STIM / "pairs.csv")))
    prim = {p["champion"]: p["control"] for p in pairs if p["control"].startswith("unselected_")}
    sec = {p["champion"]: p["control"] for p in pairs if p["control"].startswith("symscramble_")}
    champs = sorted(set(prim) & set(sec))
    blank = Image.new("L", (CANVAS, CANVAS), 255)
    cache = {}
    def img(name):
        if name == "catch_blank": return blank
        if name not in cache: cache[name] = Image.open(STIM / "plates" / f"{name}.png").convert("L")
        return cache[name]
    def pair_uri(l, r):
        im = Image.new("L", (2 * CANVAS + GAP, CANVAS), 255); im.paste(img(l), (0, 0)); im.paste(img(r), (CANVAS + GAP, 0))
        d = ImageDraw.Draw(im)
        for x0 in (0, CANVAS + GAP): d.rectangle([x0, 0, x0 + CANVAS - 1, CANVAS - 1], outline=200, width=2)
        b = io.BytesIO(); im.save(b, "PNG", optimize=True)
        return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()

    rng = np.random.default_rng(SEED); summary = []
    order = list(rng.permutation(champs))
    for k in range(a.lists):
        # walk through one shuffled order of champions so the lists together cover the pool
        pick = [order[(k * 2 * N_BLOCK + j) % len(order)] for j in range(2 * N_BLOCK)]
        blocks = [("primary", c, prim[c]) for c in pick[:N_BLOCK]] + [("secondary", c, sec[c]) for c in pick[N_BLOCK:]]
        trials = []
        for kind in ("primary", "secondary"):
            b = [t for t in blocks if t[0] == kind]; flip = rng.permutation([0, 1] * (N_BLOCK // 2) + ([int(rng.integers(2))] if N_BLOCK % 2 else []))
            trials += [(kind, x, y) if f else (kind, y, x) for (kind, x, y), f in zip(b, flip)]
        trials = [trials[i] for i in rng.permutation(len(trials))]
        half = len(trials) // 2
        src = []  # two primary and two secondary trials from the first half
        for kind in ("primary", "secondary"):
            idx = [i for i in range(half) if trials[i][0] == kind]
            src += [trials[i] for i in rng.choice(idx, N_RETEST // 2, replace=False)]
        for _, l, r in src:
            trials.insert(int(rng.integers(half + 4, len(trials) + 1)), ("retest", r, l))
        for lo in (3, len(trials) // 2 + 3):
            c = str(rng.choice([x for x in champs if x not in pick]))
            t = ("catch", "catch_blank", c) if rng.random() < .5 else ("catch", c, "catch_blank")
            trials.insert(int(rng.integers(lo, lo + len(trials) // 2 - 6)), t)
        d = OUT / f"list_{k:02d}"; d.mkdir(parents=True, exist_ok=True)
        key, rows = [], []
        for n, (kind, l, r) in enumerate(trials, 1):
            tid = f"L{k:02d}t{n:03d}"
            key.append({"list": k, "trial_id": tid, "order": n, "kind": kind, "left": l, "right": r,
                        "expected": ("right" if l == "catch_blank" else "left") if kind == "catch" else ""})
            rows.append({"trial_id": tid, "Pair": pair_uri(l, r)})
        with open(d / "trial_key.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(key[0])); w.writeheader(); w.writerows(key)
        (d / "taskbuilder_dataset.json").write_text(json.dumps(rows))
        sides = {kind: sum(1 for t in key if t["kind"] == kind and t["left"].startswith("champion")) for kind in ("primary", "secondary")}
        summary.append({"list": k, "trials": len(key), "champion_left": sides,
                        "dataset_sha256": hashlib.sha256((d / "taskbuilder_dataset.json").read_bytes()).hexdigest()[:16],
                        "dataset_mb": round((d / "taskbuilder_dataset.json").stat().st_size / 1e6, 2)})
    (OUT / "lists_summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary[:3], indent=1), f"... {len(summary)} lists")


if __name__ == "__main__":
    main()
