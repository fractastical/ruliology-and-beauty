#!/usr/bin/env python3
# /// script
# requires-python = ">=3.13"
# dependencies = ["numpy==2.5.5", "scipy==1.18.1", "pillow==13.0.0"]
# ///
"""Draft stimulus pool for the matched v3 study (design stage; nothing here has been shown to anyone).

Part 1 (does evolution add anything beyond what long-lived rules look like?): every plate shows the
first H = 300 rows of a pattern, so no ending is visible for any type and lifetime is not displayed.

Types (all rendered identically: 5 greys as in v2, 2 px per cell, central 301 cells, 640 px canvas):
  champion    the 79 symmetric champions of the sweep (genomes in data/rulioorganism_aesthetics_pilot.json)
  unselected  random symmetric rules with 300 <= L < 1500 found by scripts/rulioorganism_v3_search.py
              (no evolution); matched one-to-one to champions on the displayed window
  symscramble each champion with the cells strictly inside each row's half-span shuffled and mirrored:
              keeps symmetry, every row's ends and colour counts; destroys branching and row alignment
  asymmetric  asymmetric champions (L >= 300) re-evolved as in scripts/rulioorganism_reanalysis.py
              (seeds s+100000, 2,000 mutations); matched one-to-one to champions on the window

Usage: uv run scripts/rulioorganism_v3_stimuli.py <unselected.jsonl> [more.jsonl ...]
Writes studies/rulioorganism_2afc_v3/stimuli_draft/{plates/*.png, manifest.csv, balance.json, preview.png}.
"""
import csv, hashlib, json, pathlib, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rulioorganism_reanalysis as R  # noqa: E402

H, SCALE, CANVAS = 300, 2, 640
MONO = np.array([255, 0x1e, 0x55, 0x8c, 0xbd], np.uint8)
OUT = HERE.parent / "studies/rulioorganism_2afc_v3/stimuli_draft"
SEED = 20261212


def window(g):
    """First H rows, empty columns dropped, then at most the central 301 columns of what remains
    (odd, so symmetric patterns stay symmetric; drifting asymmetric patterns stay in frame)."""
    g = g[:H]
    cols = np.flatnonzero(g.any(0)); g = g[:, cols[0]:cols[-1] + 1]
    if g.shape[1] > H + 1:
        c0 = (g.shape[1] - H - 1) // 2; g = g[:, c0:c0 + H + 1]
    return g


def feats(g):
    o = g > 0
    return {"rows": int(g.shape[0]), "width": int(g.shape[1]), "ink": float(o.mean()),
            "rowgap": R.row_gap(o), "holes": R.hole_fraction(o)}


def sym_scramble(g, rng):
    """Shuffle cells strictly inside each row's left half-span, then mirror. g must be mirror-symmetric
    with odd width; row ends, the centre column and each row's colour counts are kept exactly."""
    assert (g == g[:, ::-1]).all() and g.shape[1] % 2 == 1
    out, mid = g.copy(), g.shape[1] // 2
    for y in range(g.shape[0]):
        xs = np.flatnonzero(g[y])
        if xs.size == 0 or xs[0] + 1 >= mid: continue
        seg = out[y, xs[0] + 1:mid].copy(); rng.shuffle(seg)
        out[y, xs[0] + 1:mid] = seg; out[y, mid + 1:xs[-1]] = seg[::-1]
    assert (out == out[:, ::-1]).all()
    return out


def render(g):
    im = MONO[np.kron(g, np.ones((SCALE, SCALE), np.uint8))]
    c = np.full((CANVAS, CANVAS), 255, np.uint8)
    y0, x0 = (CANVAS - im.shape[0]) // 2, (CANVAS - im.shape[1]) // 2
    c[y0:y0 + im.shape[0], x0:x0 + im.shape[1]] = im
    return Image.fromarray(c)


def match(A, B):
    """Optimal one-to-one assignment on log width, ink, row gap, holes (standardised)."""
    X = lambda S: np.array([[np.log(s["width"]), s["ink"], s["rowgap"], s["holes"]] for s in S])
    a, b = X(A), X(B); sd = np.vstack([a, b]).std(0)
    C = np.sqrt((((a[:, None] - b[None]) / sd) ** 2).sum(-1)); r, c = linear_sum_assignment(C)
    return r, c, C[r, c]


def smd(A, B, k):
    a, b = np.array([s[k] for s in A], float), np.array([s[k] for s in B], float)
    if k == "width": a, b = np.log(a), np.log(b)
    return round(float((a.mean() - b.mean()) / np.sqrt((a.var() + b.var()) / 2)), 3)


def main():
    R.compile_engine(); rng = np.random.default_rng(SEED)
    champ = []
    for m in R.PILOT["records"]["evolved_sym_long"]:
        full, _ = R.grid_of(R.T2O_lut(m["genome"]), 1500); g = window(full)
        champ.append({"type": "champion", "source": f"sweep seed {m['seed']}", "genome": m["genome"],
                      "lifetime": int(full.shape[0]), "g": g, **feats(g)})
    unsel, seen = [], set()
    for path in sys.argv[1:]:
        for line in open(path):
            h = json.loads(line)
            if h["seed"] in seen: continue
            seen.add(h["seed"]); gen = np.array(h["genome"], np.uint8)
            full, _ = R.grid_of(gen[R.T2O], 1500); g = window(full)
            unsel.append({"type": "unselected", "source": f"search seed {h['seed']}", "genome": "".join(map(str, h["genome"])),
                          "lifetime": int(h["L"]), "g": g, **feats(g)})
    with ProcessPoolExecutor() as ex:
        evo = list(ex.map(R.evolve, [(s + 100000, np.arange(125), 2000, 1500) for s in range(1, 101)], chunksize=5))
    asym = []
    for s, (f, lut) in zip(range(1, 101), evo):
        if f < 300: continue
        full, _ = R.grid_of(np.array(lut, np.uint8), 1500); g = window(full)
        asym.append({"type": "asymmetric", "source": f"asymmetric seed {s + 100000}", "genome": "".join(map(str, lut)),
                     "lifetime": int(full.shape[0]), "g": g, **feats(g)})
    scr = []
    for c in champ:
        g = sym_scramble(c["g"], rng)
        scr.append({**c, "type": "symscramble", "source": c["source"] + " (symmetric scramble)", "g": g, **feats(g)})

    ru, cu, du = match(champ, unsel); ra, ca, da = match(champ, asym)
    bal = {"n": {"champion": len(champ), "unselected": len(unsel), "asymmetric": len(asym)}}
    for name, (r, c, d, B) in {"champion_vs_unselected": (ru, cu, du, unsel), "champion_vs_asymmetric": (ra, ca, da, asym)}.items():
        o = np.argsort(d); bal[name] = {}
        for q in (len(o), 60, 40):
            idx = o[:q]; A_, B_ = [champ[r[i]] for i in idx], [B[c[i]] for i in idx]
            bal[name][f"best_{q}"] = {k: smd(A_, B_, k) for k in ("width", "ink", "rowgap", "holes", "lifetime")} | {"max_distance": round(float(d[idx].max()), 2)}
    bal["champion_vs_symscramble"] = {k: smd(champ, scr, k) for k in ("width", "ink", "rowgap", "holes")}

    (OUT / "plates").mkdir(parents=True, exist_ok=True)
    rows, pid = [], {}
    def save(s, name):
        render(s["g"]).save(OUT / "plates" / f"{name}.png", optimize=True)
        rows.append({"plate": name, **{k: s[k] for k in ("type", "source", "genome", "lifetime", "rows", "width")},
                     **{k: round(s[k], 4) for k in ("ink", "rowgap", "holes")}})
    for i, c in enumerate(champ):
        save(c, f"champion_{i:02d}"); save(scr[i], f"symscramble_{i:02d}")
    pair_rows = []
    for tag, (r, c, d, B) in {"unselected": (ru, cu, du, unsel), "asymmetric": (ra, ca, da, asym)}.items():
        for k in np.argsort(d):
            name = f"{tag}_{int(r[k]):02d}"; save(B[c[k]], name)
            pair_rows.append({"champion": f"champion_{int(r[k]):02d}", "control": name, "distance": round(float(d[k]), 3)})
    for i in range(len(champ)):
        pair_rows.append({"champion": f"champion_{i:02d}", "control": f"symscramble_{i:02d}", "distance": ""})
    with open(OUT / "manifest.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    with open(OUT / "pairs.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(pair_rows[0])); w.writeheader(); w.writerows(pair_rows)
    h = hashlib.sha256()
    for p in sorted((OUT / "plates").glob("*.png")): h.update(p.name.encode()); h.update(p.read_bytes())
    bal["plate_set_sha256"] = h.hexdigest()
    (OUT / "balance.json").write_text(json.dumps(bal, indent=1))

    # preview: 4 champions, each with its unselected, symmetric-scramble and asymmetric partners
    um = {int(a): int(b) for a, b in zip(ru, cu)}; am = {int(a): int(b) for a, b in zip(ra, ca)}
    both = [int(ru[k]) for k in np.argsort(du) if int(ru[k]) in am]
    picks = [both[j] for j in np.linspace(0, len(both) - 1, 4).astype(int)]
    grid = []
    for i in picks:
        row = [render(x["g"]).resize((240, 240)) for x in (champ[i], unsel[um[i]], scr[i], asym[am[i]])]
        grid.append(np.hstack([np.pad(np.asarray(im), 4, constant_values=200) for im in row]))
    Image.fromarray(np.vstack(grid)).save(OUT / "preview.png")
    print(json.dumps(bal, indent=1))


if __name__ == "__main__":
    main()
