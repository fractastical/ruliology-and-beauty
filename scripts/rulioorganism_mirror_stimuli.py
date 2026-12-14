#!/usr/bin/env python3
# /// script
# requires-python = ">=3.13"
# dependencies = ["numpy==2.5.5", "scipy==1.18.1", "pillow==13.0.0", "pandas"]
# ///
"""Symmetry check, stage 3: the same organism with and without mirror symmetry.

Two directions, so that editing an image cannot by itself favour the symmetric side:
  * make-symmetric: an upright asymmetric organism against a copy in which one half, about the column
    through the organism's median row centre, is mirrored onto the other. Candidates are the stage-2
    pool (3,000 asymmetric lineages; alive 300-1,500 steps; drift < 0.5 mean widths). A candidate is
    eligible only if, for the half used, no row that has ink becomes empty and the ink count stays within
    0.8-1.25 of the original (so the edit does not visibly break the organism); of the two halves the one
    with ink closest to the original is used. 20 eligible organisms are drawn at random.
  * break-symmetry: a symmetric champion (20 of the 40 used in stage 2, drawn at random) against a copy in which every cell
    right of the centre column is moved down by d = max(5, round(0.08 * lifetime)) rows. Every cell is
    kept (ink identical); the organism is d rows taller and no longer mirror-symmetric.
Symmetric plates are named sym_*, asymmetric asym_*, so the stage-1/2 analysis scores them unchanged.
2 lists x 24 trials: 10 make-symmetric + 10 break-symmetry pairs (symmetric side 10/10), 2 retests, 2 catch.
Writes studies/rulioorganism_symmetry/stage3_mirror/{stimuli/..., trials/list_0X/...}.
"""
import base64, csv, hashlib, io, json, pathlib, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image, ImageDraw

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import rulioorganism_reanalysis as R  # noqa: E402
from rulioorganism_symmetry_stimuli import render, PW, PH, GAP, CAP  # noqa: E402
from rulioorganism_symmetry_upright_stimuli import lean  # noqa: E402

S2 = ROOT / "studies/rulioorganism_symmetry/stage2_upright/stimuli"
ST = ROOT / "studies/rulioorganism_symmetry/stage3_mirror"; STIM = ST / "stimuli"
(STIM / "plates").mkdir(parents=True, exist_ok=True)
SEED, PER_DIR = 20261217, 20


def centre_col(g):
    m = g > 0; x = np.arange(g.shape[1])
    c = [(x * r).sum() / r.sum() for r in m if r.any()]
    return int(round(np.median(c)))


def mirror_half(g, c, side):
    h, w = g.shape; half = max(c, w - 1 - c)
    out = np.zeros((h, 2 * half + 1), np.uint8)
    for y in range(h):
        row = np.zeros(2 * half + 1, np.uint8)
        src = g[y, :c][::-1] if side == "left" else g[y, c + 1:]          # cells moving away from the axis
        src = src[:half]
        row[half] = g[y, c]; row[half + 1:half + 1 + len(src)] = src; row[half - len(src):half] = src[::-1]
        out[y] = row
    nz = np.flatnonzero(out.any(0)); return out[:, nz[0]:nz[-1] + 1]


def shift_right(g, d):
    h, w = g.shape; c = w // 2
    out = np.zeros((h + d, w), np.uint8)
    out[:h, :c + 1] = g[:, :c + 1]; out[d:, c + 1:] = g[:, c + 1:]
    return out


def mirror_score(g): return float(np.mean(g == g[:, ::-1]))


def evolve_one(seed): return R.evolve((seed, np.arange(125), 2000, CAP))


def main():
    R.compile_engine()
    pairs = list(csv.DictReader(open(S2 / "pairs.csv")))
    rng = np.random.default_rng(SEED)
    sy_idx = sorted(rng.choice(len(pairs), PER_DIR, replace=False).tolist())
    seeds = [s + 100000 for s in range(1, 3001)]
    with ProcessPoolExecutor() as ex: lut = list(ex.map(evolve_one, seeds, chunksize=20))
    elig = []
    for seed, (fit, lt) in zip(seeds, lut):
        if fit < 300: continue
        g, dead = R.grid_of(np.array(lt, np.uint8), CAP)
        if not dead or lean(g) >= 0.5: continue
        c = centre_col(g); ink = (g > 0).sum(); best = None
        for side in ("left", "right"):
            mg = mirror_half(g, c, side)
            if mg.shape[0] != g.shape[0] or np.any(g.any(1) & ~mg.any(1)): continue
            r_ = (mg > 0).sum() / ink
            if 0.8 <= r_ <= 1.25 and (best is None or abs(r_ - 1) < abs(best[1] - 1)): best = (side, r_, mg)
        if best: elig.append((seed, g, c, best))
    print("upright pool eligible for mirroring:", len(elig))
    take = sorted(rng.choice(len(elig), PER_DIR, replace=False).tolist())
    sym_rec = {i: m for i, m in enumerate(R.PILOT["records"]["evolved_sym_long"])}
    items, rows = [], []
    for k, j in enumerate(take):
        seed, g, c, (side, r_, mg) = elig[j]
        items.append(("make_symmetric", f"sym_mirror_{k:02d}", mg, f"asym_orig_{k:02d}", g,
                      f"asymmetric evolve seed {seed}, {side} half mirrored about column {c}"))
    for k, i in enumerate(sy_idx):
        name = pairs[i]["symmetric"]; g, dead = R.grid_of(R.T2O_lut(sym_rec[int(name.split("_")[1])]["genome"]), CAP); assert dead
        d = max(5, round(0.08 * g.shape[0]))
        items.append(("break_symmetry", f"sym_champ_{k:02d}", g, f"asym_shift_{k:02d}", shift_right(g, d),
                      f"{name}, right half shifted down {d} rows"))
    for direction, sn, sg, an, ag, note in items:
        for nm, gg in ((sn, sg), (an, ag)):
            plate, sc = render(gg); plate.save(STIM / "plates" / f"{nm}.png", optimize=True)
            rows.append({"plate": nm, "direction": direction, "symmetric": int(nm.startswith("sym_")), "height": gg.shape[0],
                         "width": gg.shape[1], "ink_cells": int((gg > 0).sum()), "ink_share": round(float((gg > 0).mean()), 4),
                         "mirror": round(mirror_score(gg), 3), "scale_px_per_cell": round(sc, 3), "note": note})
    with open(STIM / "manifest.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    P = {r["plate"]: r for r in rows}; bal = {}
    for direction in ("make_symmetric", "break_symmetry"):
        its = [x for x in items if x[0] == direction]
        def smd(key):
            a = np.array([P[x[3]][key] for x in its], float); s = np.array([P[x[1]][key] for x in its], float)
            return round(float((s.mean() - a.mean()) / np.sqrt((s.var() + a.var()) / 2)), 2)
        bal[direction] = {"pairs": len(its), "smd_sym_minus_asym": {k: smd(k) for k in ("height", "width", "ink_cells", "ink_share")},
                          "mirror_mean": {"symmetric": round(np.mean([P[x[1]]["mirror"] for x in its]), 3),
                                          "asymmetric": round(np.mean([P[x[3]]["mirror"] for x in its]), 3)}}
    bal["plate_set_sha256"] = hashlib.sha256(b"".join((STIM / "plates" / f"{r['plate']}.png").read_bytes() for r in rows)).hexdigest()
    json.dump(bal, open(STIM / "balance.json", "w"), indent=1)
    prev = Image.new("RGB", (8 * (PW // 2 + 12), PH // 2), (200, 200, 200))
    show = [items[0], items[1], items[PER_DIR], items[PER_DIR + 1]]
    for k, (_, sn, _, an, _, _) in enumerate(show):
        for m, nm in enumerate((sn, an)):
            prev.paste(Image.open(STIM / "plates" / f"{nm}.png").resize((PW // 2, PH // 2), Image.BOX), ((2 * k + m) * (PW // 2 + 12), 0))
    prev.save(STIM / "preview.png")

    blank = Image.new("RGB", (PW, PH), "white"); cache = {}
    img = lambda n: blank if n == "catch_blank" else cache.setdefault(n, Image.open(STIM / "plates" / f"{n}.png").convert("RGB"))
    def uri(l, r_):
        im = Image.new("RGB", (2 * PW + GAP, PH), "white"); im.paste(img(l), (0, 0)); im.paste(img(r_), (PW + GAP, 0))
        dr = ImageDraw.Draw(im)
        for x0 in (0, PW + GAP): dr.rectangle([x0, 0, x0 + PW - 1, PH - 1], outline=(200, 200, 200), width=2)
        b = io.BytesIO(); im.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(b, "PNG", optimize=True)
        return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()
    summary = []
    for lst in range(2):
        chosen = [x for x in items if x[0] == "make_symmetric"][lst * 10:lst * 10 + 10] + [x for x in items if x[0] == "break_symmetry"][lst * 10:lst * 10 + 10]
        flip = np.concatenate([rng.permutation([0, 1] * 5), rng.permutation([0, 1] * 5)])
        trials = [("symmetry", x[0], x[1], x[3]) if f else ("symmetry", x[0], x[3], x[1]) for x, f in zip(chosen, flip)]
        trials = [trials[j] for j in rng.permutation(len(trials))]
        for _, dirn, l, r_ in [trials[j] for j in rng.choice(10, 2, replace=False)]:
            trials.insert(int(rng.integers(14, len(trials) + 1)), ("retest", dirn, r_, l))
        others = [r["plate"] for r in rows if r["plate"] not in {t[2] for t in trials} | {t[3] for t in trials}]
        for lo in (3, 14):
            c_ = str(rng.choice(others)); t = ("catch", "", "catch_blank", c_) if rng.random() < .5 else ("catch", "", c_, "catch_blank")
            trials.insert(int(rng.integers(lo, lo + 6)), t)
        dd = ST / "trials" / f"list_{lst:02d}"; dd.mkdir(parents=True, exist_ok=True); key, data = [], []
        for n, (kind, dirn, l, r_) in enumerate(trials, 1):
            tid = f"M{lst:02d}t{n:03d}"
            key.append({"list": lst, "trial_id": tid, "order": n, "kind": kind, "direction": dirn, "left": l, "right": r_,
                        "expected": ("right" if l == "catch_blank" else "left") if kind == "catch" else ""})
            data.append({"trial_id": tid, "Pair": uri(l, r_)})
        with open(dd / "trial_key.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(key[0])); w.writeheader(); w.writerows(key)
        (dd / "taskbuilder_dataset.json").write_text(json.dumps(data))
        summary.append({"list": lst, "trials": len(key),
                        "sym_left": sum(t["kind"] == "symmetry" and t["left"].startswith("sym_") for t in key),
                        "by_direction": {d_: sum(t["kind"] == "symmetry" and t["direction"] == d_ for t in key) for d_ in ("make_symmetric", "break_symmetry")},
                        "trial_key_sha256": hashlib.sha256((dd / "trial_key.csv").read_bytes()).hexdigest(),
                        "dataset_sha256": hashlib.sha256((dd / "taskbuilder_dataset.json").read_bytes()).hexdigest(),
                        "dataset_mb": round((dd / "taskbuilder_dataset.json").stat().st_size / 1e6, 2)})
    (ST / "trials" / "lists_summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(bal, indent=1)); print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
