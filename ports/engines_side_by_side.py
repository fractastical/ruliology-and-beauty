#!/usr/bin/env python3
"""Grow ONE organism in five independent engines and compare the space-time grids cell for cell.

Organism: the lineage seed 3 reaches after 300 mutations at cap 400 (lifetime 271, width 73), the one the
Wolfram Language self-test also uses. Engines:
  rust     ports/rulio-rs           `rulio develop`
  lean     morphoeval Ruliobiology.lean  `lean --run ... develop`
  python   scripts/rulioorganism_reanalysis.py `grid_of` (NumPy)
  wolfram  ports/wolfram/Rulioorganism.wl `RulioGrid` under Mathics3 (not Mathematica)
  indep    shimmeringvoid/ruliobiology `grow` (independent public implementation, ../external)
Writes ports/engines_side_by_side.json and ports/engines_side_by_side.npz (one grid per engine).

Run from the repository root:
  uv run --with numpy==2.5.5 --with scipy==1.18.1 --with pillow==13.0.0 --with matplotlib python3 ports/engines_side_by_side.py
"""
import hashlib, json, pathlib, subprocess, sys, time
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT.parent / "external" / "ruliobiology"))
import rulioorganism_reanalysis as R  # noqa: E402
import ruliobiology.ca1d as sv  # noqa: E402

G = "020202020104134410240133031311142104210242024211202304002040133130442040022"
CAP = 400
RULIO = ROOT / "ports/rulio-rs/target/release/rulio"
LEAN = ROOT.parent / "infinitemorphospace/morphoeval/lean/Ruliobiology.lean"


def from_stages(stages):
    lo = min(o for o, _ in stages); hi = max(o + len(c) for o, c in stages)
    g = np.zeros((len(stages), hi - lo), np.uint8)
    for y, (o, c) in enumerate(stages): g[y, o - lo:o - lo + len(c)] = [int(ch) for ch in c]
    return g


def rust():
    d = json.loads(subprocess.run([str(RULIO), "develop", G, str(CAP)], capture_output=True, text=True, check=True).stdout)
    return from_stages([(s["offset"], s["cells"]) for s in d["stages"]])


def lean():
    out = subprocess.run(["lean", "--run", str(LEAN), "develop", G, str(CAP)], capture_output=True, text=True, check=True).stdout
    d = json.loads(out.splitlines()[0])
    return from_stages([(s["offset"], s["cells"]) for s in d["stages"]])


def python():
    R.compile_engine(); g, _ = R.grid_of(np.asarray(R.T2O_lut([int(c) for c in G]), np.uint8), CAP); return g


def indep():
    return np.asarray(sv.grow(sv.Rule(np.asarray(R.T2O_lut([int(c) for c in G]), np.uint8), 5), max_steps=CAP), np.uint8)


def wolfram():
    code = f'Get["mathics_shim.m"]; genome = "{G}"; cap = {CAP}; Get["export_grid.wls"]'
    out = subprocess.run(["uv", "run", "-q", "--python", "3.12", "--with", "Mathics3", "--with", "packaging", "mathics", "-q", "-c", code],
                         cwd=ROOT / "ports/wolfram", capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=1800).stdout
    body = "".join(out[out.index("GRID:") + 5:].split())  # Mathics wraps long output lines
    rows = [r for r in body.split(",") if r]
    return np.array([[int(ch) for ch in row] for row in rows], np.uint8)


grids, rep = {}, {"genome": G, "cap": CAP, "date": time.strftime("%Y-%m-%d"), "engines": {}}
for name, fn in [("rust", rust), ("lean", lean), ("python", python), ("indep", indep), ("wolfram", wolfram)]:
    t = time.time()
    try:
        g = fn(); grids[name] = g
        rep["engines"][name] = {"shape": list(g.shape), "live_cells": int((g > 0).sum()),
                                "sha256": hashlib.sha256(g.tobytes() + bytes(str(g.shape), "ascii")).hexdigest()[:16],
                                "seconds": round(time.time() - t, 1)}
    except Exception as e:  # report, do not hide
        rep["engines"][name] = {"error": repr(e)[:300]}
    print(name, rep["engines"][name], flush=True)
ref = grids.get("rust")
rep["identical_to_rust"] = {k: bool(ref is not None and v.shape == ref.shape and (v == ref).all()) for k, v in grids.items()}
json.dump(rep, open(ROOT / "ports/engines_side_by_side.json", "w"), indent=1)
np.savez_compressed(ROOT / "ports/engines_side_by_side.npz", **grids)
print(json.dumps(rep["identical_to_rust"]))
