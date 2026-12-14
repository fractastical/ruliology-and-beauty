#!/usr/bin/env python3
"""Build v2 stimuli for the rulioorganism 2AFC beauty study (after the n=10 soft launch).

Changes from v1 (scripts/rulioorganism_aesthetics_prolific_stimuli.py):
1. Matched-pair primary block: each long-lived symmetric champion is shown against its OWN
   row-span scramble: in every row, all cells (live and void) between the leftmost and
   rightmost live cell are shuffled. Per-row live-cell counts are kept exactly; the outline only
   approximately, since end cells are shuffled too (in the 40 plates, 150-374 rows per pair have
   a moved edge, by up to 60 px). Symmetry and branching are destroyed; enclosed holes are reduced
   but not removed (all 40 scrambles still contain some). (The pilot's
   scramble_within_silhouette only permutes grey levels among live cells, which leaves the
   live/void pattern, and so nearly the whole visible image, unchanged.)
   40 organisms -> 40 matched trials per participant.
2. Fixed cell size: every plate is drawn at exactly 1 screen pixel per CA cell, cropped to a
   480 x 480-cell window and centred on a 512 px canvas. No resampling, so no regime looks
   "blockier" than another. Short-lived organisms now appear at their true (small) size.
3. Cross-regime block balanced by design: 4 trials per regime pairing, 2 for pairings with
   short_lived (exploratory only: shown at true size, which is tiny) -> 32 trials.
4. 6 retests (flipped matched pairs, second half) + 2 catch (blank vs structured) = 80 trials.

Writes studies/rulioorganism_2afc_v2/: plates/, plates_manifest.json, taskbuilder_dataset.json,
trial_key.csv, STIMULUS_HASH.txt.
"""
from __future__ import annotations
import base64, csv, hashlib, io, itertools, json, math, pathlib, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image, ImageDraw

HERE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "scripts"))
import rulioorganism_aesthetics_pilot as P  # noqa: E402

OUT = HERE / "studies" / "rulioorganism_2afc_v2"
PLATES = OUT / "plates"
N_MATCHED = 40          # sym_long organisms (each with its own scramble)
N_OTHER = 20            # asym_long, short_lived, class3
WIN = 480               # cells shown per axis at most (1 cell = 1 px)
CANVAS = 512
N_CROSS_PER_PAIRING = 4
N_CROSS_SHORT = 2       # short_lived is exploratory
N_RETEST = 6
MONO = [(255, 255, 255), (0x1e,) * 3, (0x55,) * 3, (0x8c,) * 3, (0xbd,) * 3]
SEED = 20261210
REGIMES = ["sym_long", "scrambled", "asym_long", "short_lived", "class3"]


def crop(g: np.ndarray) -> np.ndarray:
    """Top WIN rows (organisms grow downward from the seed), central WIN columns."""
    g = g[:WIN]
    if g.shape[1] > WIN:
        c0 = (g.shape[1] - WIN) // 2
        g = g[:, c0:c0 + WIN]
    return g


def scramble_row_span(g: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    out = g.copy()
    for y in range(g.shape[0]):
        xs = np.nonzero(g[y])[0]
        if xs.size:
            seg = out[y, xs[0]:xs[-1] + 1]
            rng.shuffle(seg)
    return out


def render(g: np.ndarray) -> Image.Image:
    pal = np.array(MONO, dtype=np.uint8)
    im = Image.fromarray(pal[g])
    canvas = Image.new("RGB", (CANVAS, CANVAS), (255, 255, 255))
    canvas.paste(im, ((CANVAS - im.width) // 2, (CANVAS - im.height) // 2))
    return canvas


def _sym(seed):
    return P.evolve_symmetric(seed, 2000, 1500)


def _asym(seed):
    return P.evolve_asymmetric(seed, 2000, 1500)


def png_bytes(im: Image.Image) -> bytes:
    buf = io.BytesIO()
    im.convert("P", palette=Image.ADAPTIVE, colors=8).save(buf, "PNG", optimize=True)
    return buf.getvalue()


def main() -> None:
    rng = np.random.default_rng(SEED)
    pilot = json.loads((HERE / "data/rulioorganism_aesthetics_pilot.json").read_text())
    rec = pilot["records"]
    pick = lambda xs, n: sorted(rng.choice(xs, size=n, replace=False).tolist())

    grids: dict[str, list[tuple[str, np.ndarray]]] = {}
    sym_long = rec["evolved_sym_long"]
    g_sym = []
    for i in pick(list(range(len(sym_long))), N_MATCHED):
        r = sym_long[i]
        lut = P.genome_to_lut(np.array([int(c) for c in r["genome"]], dtype=np.uint8))
        g_sym.append((f"seed{r['seed']}", crop(P.develop_lut(lut, 1500, 1, record_grid=True)["grid"])))
    grids["sym_long"] = g_sym
    # scramble the cropped grid, so the matched pair shares the visible window (edges can still move)
    grids["scrambled"] = [(k, scramble_row_span(g, rng)) for k, g in g_sym]

    asym_seeds = pick([r["seed"] for r in rec["evolved_asym_long"]], N_OTHER)
    short_seeds = pick(sorted({r["seed"] for r in rec["evolved_sym_short"]}), N_OTHER)
    with ProcessPoolExecutor(8) as ex:
        asym = list(ex.map(_asym, asym_seeds))
        syms = list(ex.map(_sym, short_seeds))
    grids["asym_long"] = []
    for L in asym:
        lut = np.array([int(c) for c in L["lut"]], dtype=np.uint8)
        grids["asym_long"].append((f"seed{L['seed']}", crop(P.develop_lut(lut, 1500, 1, record_grid=True)["grid"])))
    grids["short_lived"] = []
    for L in syms:
        b = next(b for b in L["breakthroughs"][1:] if 10 <= b[1] < 50)
        lut = P.genome_to_lut(np.array([int(c) for c in b[2]], dtype=np.uint8))
        grids["short_lived"].append((f"seed{L['seed']}_L{b[1]}", crop(P.develop_lut(lut, 1500, 1, record_grid=True)["grid"])))
    grids["class3"] = []
    att = 0
    while len(grids["class3"]) < N_OTHER:
        att += 1
        gen = rng.integers(0, 5, size=75, dtype=np.uint8); gen[0] = 0
        lut = P.genome_to_lut(gen)
        dev = P.develop_lut(lut, 500, 1, record_grid=True)
        if dev["terminated"] or dev["grid"] is None or dev["grid"].shape[1] < 80:
            continue
        dd = P.derrida_damage_lut(lut, dev["grid"], horizon=30)
        if math.isnan(dd) or dd < 0.35:
            continue
        grids["class3"].append((f"att{att}", crop(dev["grid"])))

    PLATES.mkdir(parents=True, exist_ok=True)
    plates, imgs = [], {}
    for regime in REGIMES:
        for j, (src, g) in enumerate(grids[regime]):
            pid = f"{regime}_{j:02d}"
            im = render(g)
            b = png_bytes(im)
            (PLATES / f"{pid}.png").write_bytes(b)
            imgs[pid] = im
            plates.append({"plate_id": pid, "regime": regime, "source": src,
                           "rows_shown": int(g.shape[0]), "cols_shown": int(g.shape[1]),
                           "live_cells": int((g > 0).sum()), "sha256": hashlib.sha256(b).hexdigest()})
    imgs["catch_blank"] = Image.new("RGB", (CANVAS, CANVAS), (255, 255, 255))
    by_regime = {r: [p["plate_id"] for p in plates if p["regime"] == r] for r in REGIMES}

    def pair_uri(a: str, b: str) -> str:
        gap = 48
        im = Image.new("RGB", (2 * CANVAS + gap, CANVAS), (255, 255, 255))
        im.paste(imgs[a], (0, 0)); im.paste(imgs[b], (CANVAS + gap, 0))
        d = ImageDraw.Draw(im)
        for x0 in (0, CANVAS + gap):
            d.rectangle([x0, 0, x0 + CANVAS - 1, CANVAS - 1], outline=(200, 200, 200), width=2)
        return "data:image/png;base64," + base64.b64encode(png_bytes(im)).decode()

    def lr(a, b):
        return (a, b) if rng.random() < 0.5 else (b, a)

    # matched block: sym_long_i vs scrambled_i, sides counterbalanced (exactly half each way)
    flip = rng.permutation([0] * (N_MATCHED // 2) + [1] * (N_MATCHED - N_MATCHED // 2))
    matched = [(("scrambled_%02d" % i, "sym_long_%02d" % i) if f else ("sym_long_%02d" % i, "scrambled_%02d" % i))
               for i, f in enumerate(flip)]
    # cross-regime block: 4 per unordered regime pairing, plates drawn without reuse where possible;
    # sym_long vs scrambled here uses NON-matched organisms
    cross, used = [], {r: list(rng.permutation(by_regime[r])) for r in REGIMES}
    for ra, rb in itertools.combinations(REGIMES, 2):
        for _ in range(N_CROSS_SHORT if "short_lived" in (ra, rb) else N_CROSS_PER_PAIRING):
            while True:
                a, b = used[ra].pop(), used[rb].pop()
                if not (a.split("_")[-1] == b.split("_")[-1] and {ra, rb} == {"sym_long", "scrambled"}):
                    break
            for r, p in ((ra, a), (rb, b)):
                if not used[r]:
                    used[r] = list(rng.permutation(by_regime[r]))
            cross.append(lr(a, b))
    trials = [("matched", a, b) for a, b in matched] + [("cross", a, b) for a, b in cross]
    trials = [trials[i] for i in rng.permutation(len(trials))]
    # retests: flip of matched trials from the first half, placed in the second half
    first_half = [t for t in trials[: len(trials) // 2] if t[0] == "matched"]
    for k in rng.choice(len(first_half), N_RETEST, replace=False):
        _, a, b = first_half[k]
        trials.insert(int(rng.integers(len(trials) // 2 + 5, len(trials) + 1)), ("retest", b, a))
    for half in (0, 1):
        s_ = str(rng.choice(by_regime["sym_long"] + by_regime["class3"]))
        lo = 3 if half == 0 else len(trials) // 2 + 3
        trials.insert(int(rng.integers(lo, lo + len(trials) // 2 - 6)), ("catch", *lr("catch_blank", s_)))

    rows, key = [], []
    for n, (kind, a, b) in enumerate(trials, 1):
        tid = f"t{n:03d}"
        rows.append({"trial_id": tid, "Pair": pair_uri(a, b)})
        key.append({"trial_id": tid, "order": n, "kind": kind, "left": a, "right": b,
                    "expected": ("left" if b == "catch_blank" else "right") if kind == "catch" else ""})

    (OUT / "taskbuilder_dataset.json").write_text(json.dumps(rows))
    (OUT / "plates_manifest.json").write_text(json.dumps(plates, indent=1))
    with open(OUT / "trial_key.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(key[0])); w.writeheader(); w.writerows(key)
    pilot_sha = hashlib.sha256((HERE / "data/rulioorganism_aesthetics_pilot.json").read_bytes()).hexdigest()
    set_sha = hashlib.sha256("".join(sorted(p["sha256"] for p in plates)).encode()).hexdigest()
    counts = {k: sum(t[0] == k for t in trials) for k in ("matched", "cross", "retest", "catch")}
    (OUT / "STIMULUS_HASH.txt").write_text(
        f"plate_set_sha256 {set_sha}\npilot_json_sha256 {pilot_sha}\nrng_seed {SEED}\n"
        f"plates {len(plates)} trials_per_participant {len(rows)} {json.dumps(counts)}\n")
    print(open(OUT / "STIMULUS_HASH.txt").read())
    print("dataset MB", round((OUT / "taskbuilder_dataset.json").stat().st_size / 1e6, 2))


if __name__ == "__main__":
    main()
