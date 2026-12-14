#!/usr/bin/env python3
# /// script
# requires-python = ">=3.13"
# dependencies = ["numpy==2.5.5", "pillow==13.0.0"]
# ///
"""Trial lists for the v4 PILOT (exploratory; nothing launched). Adapted from rulioorganism_v3_trials.py.

Each list is one Prolific Task Builder batch. Raters are spread evenly over K lists, so the pairs a
rater sees are a random draw from the pool rather than one shared set.

Per list (default 24 trials, about 3 minutes including the consent screen):
  10 evolution  random champion vs its lifetime-matched unselected rule (pairs.csv)
  10 curation   curated champion vs a random champion not used elsewhere in the list
   2 retests    1 evolution + 1 curation trial from the first half shown again, sides swapped, in the second half
   2 catch      blank plate vs a pattern; the pattern is the expected choice
Sides are balanced within each block (5/5); order is shuffled per list.

Usage: uv run scripts/rulioorganism_v4_pilot_trials.py [--lists 4] [--per-block 10] [--retests 2]
Writes studies/rulioorganism_v4_pilot/trials/list_XX/{trial_key.csv, taskbuilder_dataset.json}
(the JSON embeds the images; it is rebuilt from the plates and is not committed).
"""
import argparse, base64, csv, hashlib, io, json, pathlib
import numpy as np
from PIL import Image, ImageDraw

ROOT = pathlib.Path(__file__).resolve().parent.parent
STIM = ROOT / "studies/rulioorganism_v4_pilot/stimuli"
OUT = ROOT / "studies/rulioorganism_v4_pilot/trials"
SEED, PW, PH, GAP = 20261214, 400, 900, 48


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--lists", type=int, default=4); ap.add_argument("--per-block", type=int, default=10)
    ap.add_argument("--retests", type=int, default=2); a = ap.parse_args(); N_BLOCK, N_RETEST = a.per_block, a.retests
    pairs = list(csv.DictReader(open(STIM / "pairs.csv")))
    prim = {p["champion"]: p["control"] for p in pairs}
    man = list(csv.DictReader(open(STIM / "manifest.csv")))
    curated = sorted(m["plate"] for m in man if m["group"] == "curated")
    champs = sorted(prim)                                 # the random champions
    blank = Image.new("RGB", (PW, PH), "white")
    cache = {}
    def img(name):
        if name == "catch_blank": return blank
        if name not in cache: cache[name] = Image.open(STIM / "plates" / f"{name}.png").convert("RGB")
        return cache[name]
    def pair_uri(l, r):
        im = Image.new("RGB", (2 * PW + GAP, PH), "white"); im.paste(img(l), (0, 0)); im.paste(img(r), (PW + GAP, 0))
        d = ImageDraw.Draw(im)
        for x0 in (0, PW + GAP): d.rectangle([x0, 0, x0 + PW - 1, PH - 1], outline=(200, 200, 200), width=2)
        b = io.BytesIO(); im.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(b, "PNG", optimize=True)
        return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()

    rng = np.random.default_rng(SEED); summary = []
    order = list(rng.permutation(champs)); corder = list(rng.permutation(curated))
    for k in range(a.lists):
        # evolution: walk through one shuffled order of random champions; curation: each curated
        # champion against a random champion that is not in this list's evolution block
        ev = [order[(k * N_BLOCK + j) % len(order)] for j in range(N_BLOCK)]
        cu = [corder[(k * N_BLOCK + j) % len(corder)] for j in range(N_BLOCK)]
        partners = list(rng.choice([c for c in champs if c not in ev], N_BLOCK, replace=False))
        pick = ev + cu + partners
        blocks = [("evolution", c, prim[c]) for c in ev] + [("curation", c, str(p)) for c, p in zip(cu, partners)]
        trials = []
        for kind in ("evolution", "curation"):
            b = [t for t in blocks if t[0] == kind]; flip = rng.permutation([0, 1] * (N_BLOCK // 2) + ([int(rng.integers(2))] if N_BLOCK % 2 else []))
            trials += [(kind, x, y) if f else (kind, y, x) for (kind, x, y), f in zip(b, flip)]
        trials = [trials[i] for i in rng.permutation(len(trials))]
        half = len(trials) // 2
        src = []  # one evolution and one curation trial from the first half
        for kind in ("evolution", "curation"):
            idx = [i for i in range(half) if trials[i][0] == kind]
            src += [trials[i] for i in rng.choice(idx, N_RETEST // 2, replace=False)]
        for _, l, r in src:
            trials.insert(int(rng.integers(half + 4, len(trials) + 1)), ("retest", r, l))
        for lo in (3, len(trials) // 2 + 3):
            c = str(rng.choice([x for x in champs + curated if x not in pick]))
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
        sides = {"evolution_champion_left": sum(1 for t in key if t["kind"] == "evolution" and t["left"].startswith("champion")),
                 "curation_curated_left": sum(1 for t in key if t["kind"] == "curation" and t["left"] in curated)}
        summary.append({"list": k, "trials": len(key), "sides": sides,
                        "dataset_sha256": hashlib.sha256((d / "taskbuilder_dataset.json").read_bytes()).hexdigest()[:16],
                        "dataset_mb": round((d / "taskbuilder_dataset.json").stat().st_size / 1e6, 2)})
    (OUT / "lists_summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary[:3], indent=1), f"... {len(summary)} lists")


if __name__ == "__main__":
    main()
