#!/usr/bin/env python3
"""Build the Prolific soft-launch (n=10) stimuli for the rulioorganism 2AFC beauty study.

Follows rulioorganism_aesthetics_prolific_brief.md, primary arm only:
- 5 regimes x 20 monochrome plates = 100 unlabeled PNGs, drawn from the seeds recorded in
  data/rulioorganism_aesthetics_pilot.json (sym champions re-developed from stored genomes;
  asym champions and short-lived breakthroughs re-evolved bit-exact from their seeds;
  scrambled surrogates and Class III controls regenerated with a fixed RNG).
- Soft launch: one shared set of 80 beauty pairs + 2 catch + 8 retest (flipped) = 90 trials,
  seen by all 10 participants; every plate appears in at least one beauty pair.
- Writes plates, a SHA-256 manifest, the Task Builder dataset and the answer key.
"""
from __future__ import annotations
import base64, hashlib, io, json, math, pathlib, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "scripts"))
import rulioorganism_aesthetics_pilot as P  # noqa: E402

OUT = HERE / "studies" / "rulioorganism_2afc"
PLATES = OUT / "plates"
N_PER = 20
CANVAS = 512
CROP_ROWS = 520  # same crop as the paper's gallery
N_PARTICIPANTS = 10
N_BEAUTY, N_RETEST = 80, 8
MONO = [(255, 255, 255), (0x1e,) * 3, (0x55,) * 3, (0x8c,) * 3, (0xbd,) * 3]
SEED = 20261207


def render(grid: np.ndarray) -> Image.Image:
    g = grid[:CROP_ROWS]
    pal = np.array(MONO, dtype=np.uint8)
    im = Image.fromarray(pal[g])
    h, w = g.shape
    s = max(1, int(min((CANVAS - 32) / w, (CANVAS - 32) / h))) if max(h, w) <= CANVAS - 32 else None
    if s:
        im = im.resize((w * s, h * s), Image.NEAREST)
    else:
        f = (CANVAS - 32) / max(h, w)
        im = im.resize((max(1, round(w * f)), max(1, round(h * f))), Image.NEAREST)
    canvas = Image.new("RGB", (CANVAS, CANVAS), (255, 255, 255))
    canvas.paste(im, ((CANVAS - im.width) // 2, (CANVAS - im.height) // 2))
    return canvas.convert("P", palette=Image.ADAPTIVE, colors=8)


def _sym(seed):
    return P.evolve_symmetric(seed, 2000, 1500)


def _asym(seed):
    return P.evolve_asymmetric(seed, 2000, 1500)


def main() -> None:
    rng = np.random.default_rng(SEED)
    pilot = json.loads((HERE / "data/rulioorganism_aesthetics_pilot.json").read_text())
    rec = pilot["records"]
    pick = lambda xs: sorted(rng.choice(xs, size=N_PER, replace=False).tolist())

    grids: dict[str, list[tuple[str, np.ndarray]]] = {}
    # 1. long-lived symmetric champions (stored genomes)
    sym_long = [r for r in rec["evolved_sym_long"]]
    chosen = pick(list(range(len(sym_long))))
    g_sym = []
    for i in chosen:
        r = sym_long[i]
        lut = P.genome_to_lut(np.array([int(c) for c in r["genome"]], dtype=np.uint8))
        g_sym.append((f"seed{r['seed']}", P.develop_lut(lut, 1500, 1, record_grid=True)["grid"]))
    grids["sym_long"] = g_sym
    # 2. scrambled surrogates of those same champions
    grids["scrambled"] = [(k, P.scramble_within_silhouette(g, rng)) for k, g in g_sym]
    # 3. long-lived asymmetric champions (re-evolve recorded seeds)
    asym_seeds = pick([r["seed"] for r in rec["evolved_asym_long"]])
    with ProcessPoolExecutor(8) as ex:
        asym = list(ex.map(_asym, asym_seeds))
    grids["asym_long"] = []
    for L in asym:
        lut = np.array([int(c) for c in L["lut"]], dtype=np.uint8)
        grids["asym_long"].append((f"seed{L['seed']}", P.develop_lut(lut, 1500, 1, record_grid=True)["grid"]))
    # 4. short-lived early breakthroughs (lifetime 10-49), re-evolve recorded seeds
    short_seeds = pick(sorted({r["seed"] for r in rec["evolved_sym_short"]}))
    with ProcessPoolExecutor(8) as ex:
        sym_l = list(ex.map(_sym, short_seeds))
    grids["short_lived"] = []
    for L in sym_l:
        b = next(b for b in L["breakthroughs"][1:] if 10 <= b[1] < 50)
        lut = P.genome_to_lut(np.array([int(c) for c in b[2]], dtype=np.uint8))
        grids["short_lived"].append((f"seed{L['seed']}_L{b[1]}", P.develop_lut(lut, 1500, 1, record_grid=True)["grid"]))
    # 5. Class III unbounded controls, same filters as the pilot
    grids["class3"] = []
    att = 0
    while len(grids["class3"]) < N_PER:
        att += 1
        g = rng.integers(0, 5, size=75, dtype=np.uint8); g[0] = 0
        lut = P.genome_to_lut(g)
        dev = P.develop_lut(lut, 500, 1, record_grid=True)
        if dev["terminated"] or dev["grid"] is None or dev["grid"].shape[1] < 80:
            continue
        dd = P.derrida_damage_lut(lut, dev["grid"], horizon=30)
        if math.isnan(dd) or dd < 0.35:
            continue
        grids["class3"].append((f"att{att}", dev["grid"]))

    PLATES.mkdir(parents=True, exist_ok=True)
    plates, uri = [], {}
    for regime, items in grids.items():
        for j, (src, g) in enumerate(items):
            pid = f"{regime}_{j:02d}"
            buf = io.BytesIO(); render(g).save(buf, "PNG", optimize=True)
            b = buf.getvalue()
            (PLATES / f"{pid}.png").write_bytes(b)
            uri[pid] = "data:image/png;base64," + base64.b64encode(b).decode()
            plates.append({"plate_id": pid, "regime": regime, "source": src,
                           "rows_shown": int(min(CROP_ROWS, g.shape[0])), "width": int(g.shape[1]),
                           "sha256": hashlib.sha256(b).hexdigest()})
    # catch plates: blank vs structured
    blank = Image.new("P", (CANVAS, CANVAS), 0); blank.putpalette([255, 255, 255] * 256)
    buf = io.BytesIO(); blank.save(buf, "PNG"); uri["catch_blank"] = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()

    ids = [p["plate_id"] for p in plates]
    rows, key = [], []
    imgs = {pid: Image.open(PLATES / f"{pid}.png").convert("RGB") for pid in ids}
    imgs["catch_blank"] = Image.new("RGB", (CANVAS, CANVAS), (255, 255, 255))

    def pair_uri(a: str, b: str) -> str:
        # one side-by-side image per trial: left plate | gap | right plate, thin grey frames
        gap = 48
        im = Image.new("RGB", (2 * CANVAS + gap, CANVAS), (255, 255, 255))
        im.paste(imgs[a], (0, 0)); im.paste(imgs[b], (CANVAS + gap, 0))
        from PIL import ImageDraw
        d = ImageDraw.Draw(im)
        for x0 in (0, CANVAS + gap):
            d.rectangle([x0, 0, x0 + CANVAS - 1, CANVAS - 1], outline=(200, 200, 200), width=2)
        buf = io.BytesIO(); im.convert("P", palette=Image.ADAPTIVE, colors=8).save(buf, "PNG", optimize=True)
        return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
    # Soft-launch design: one shared trial set for all participants (Task Builder upload size),
    # every plate in >= 1 beauty pair; the full launch uses the brief's sparse per-participant design.
    order = list(rng.permutation(ids))
    pairs = {tuple(sorted(order[i:i + 2])) for i in range(0, len(order), 2)}
    while len(pairs) < N_BEAUTY:
        a, b = rng.choice(ids, 2, replace=False)
        pairs.add(tuple(sorted((a, b))))
    pairs = [tuple(rng.permutation(p)) for p in sorted(pairs)]
    rng.shuffle(pairs)
    trials = [("beauty", a, b) for a, b in pairs]
    retest_src = [pairs[i] for i in rng.choice(N_BEAUTY // 2, N_RETEST, replace=False)]
    for a, b in retest_src:
        trials.insert(int(rng.integers(N_BEAUTY // 2 + 5, len(trials) + 1)), ("retest", b, a))
    for half in (0, 1):
        s_ = str(rng.choice(ids))
        ab = ("catch_blank", s_) if rng.random() < 0.5 else (s_, "catch_blank")
        lo = 3 if half == 0 else len(trials) // 2 + 3
        trials.insert(int(rng.integers(lo, lo + len(trials) // 2 - 6)), ("catch", *ab))
    for n, (kind, a, b) in enumerate(trials, 1):
        tid = f"t{n:03d}"
        rows.append({"trial_id": tid, "Pair": pair_uri(a, b)})
        key.append({"trial_id": tid, "order": n, "kind": kind, "left": a, "right": b,
                    "expected": ("left" if b == "catch_blank" else "right") if kind == "catch" else ""})

    (OUT / "taskbuilder_dataset.json").write_text(json.dumps(rows))
    (OUT / "plates_manifest.json").write_text(json.dumps(plates, indent=1))
    import csv
    with open(OUT / "trial_key.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=key[0].keys()); w.writeheader(); w.writerows(key)
    pilot_sha = hashlib.sha256((HERE / "data/rulioorganism_aesthetics_pilot.json").read_bytes()).hexdigest()
    set_sha = hashlib.sha256("".join(sorted(p["sha256"] for p in plates)).encode()).hexdigest()
    (OUT / "STIMULUS_HASH.txt").write_text(
        f"plate_set_sha256 {set_sha}\npilot_json_sha256 {pilot_sha}\nrng_seed {SEED}\n"
        f"plates {len(plates)} trials_per_participant {len(rows)} participants {N_PARTICIPANTS}\n")
    print(open(OUT / "STIMULUS_HASH.txt").read())


if __name__ == "__main__":
    main()
