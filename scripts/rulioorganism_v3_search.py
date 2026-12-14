#!/usr/bin/env python3
# /// script
# requires-python = ">=3.13"
# dependencies = ["numpy==2.5.5", "scipy==1.18.1", "pillow==13.0.0"]
# ///
"""Brute-force search: random symmetric k=5 r=1 rules (no evolution). Keeps
(a) rules that die with 300 <= L < 1500 (finite, long-lived, unselected) and
(b) rules still alive at 1500 whose width at row 500 is <= 400 (narrow survivors).
Writes JSONL, one line per hit, with the seed so every hit is reproducible."""
import sys, json, time, numpy as np
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
import rulioorganism_reanalysis as R
import os
NARROW = os.environ.get("NARROW", "1") == "1"

def gen(seed):
    rng = np.random.default_rng(seed)
    g = rng.integers(0, 5, 75).astype(np.uint8)
    if seed % 2: g[rng.random(75) < rng.uniform(0.3, 0.9)] = 0
    g[0] = 0
    return g

def chunk(args):
    start, n = args; lib = R._lib(); out = []
    for s in range(start, start + n):
        g = gen(s); lut = g[R.T2O]
        L, _ = R.fitness(lib, lut, 1500)
        if 300 <= L < 1500:
            out.append({"seed": s, "kind": "finite", "L": L, "genome": g.tolist()})
        elif L == 0 and NARROW:
            # alive at cap? (fitness returns 0 for both instant death and survival; check survival cheaply)
            L2, _ = R.fitness(lib, lut, 60)
            if L2 == 0:  # either dies at once or survives 60
                g60, died60 = R.grid_of(lut, 60)
                if died60 or g60.shape[1] > 100: continue
                gr, died = R.grid_of(lut, 500)
                if not died and gr.shape[0] == 501 and gr.shape[1] <= 400 and (gr[-1] > 0).sum() >= 3:
                    out.append({"seed": s, "kind": "narrow_alive", "L": None, "width500": int(gr.shape[1]), "genome": g.tolist()})
    return out

if __name__ == "__main__":
    total, step = int(sys.argv[1]), 20000; BASE = int(os.environ.get("BASE", 10_000_000)); R.compile_engine()
    t0, nf, na = time.time(), 0, 0
    with open(sys.argv[2], "w") as f, ProcessPoolExecutor() as ex:
        for res in ex.map(chunk, [(s, step) for s in range(BASE, BASE + total, step)]):
            for h in res:
                f.write(json.dumps(h) + "\n"); nf += h["kind"] == "finite"; na += h["kind"] == "narrow_alive"
            f.flush()
    print(f"{total} rules, {time.time()-t0:.0f}s: finite 300-1499: {nf}; narrow alive: {na}")
