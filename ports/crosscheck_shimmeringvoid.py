#!/usr/bin/env python3
"""Cross-check our rulioorganism engine against an independent public implementation:
shimmeringvoid/ruliobiology (MIT, https://github.com/shimmeringvoid/ruliobiology, commit 1197250),
cloned to ../external/ruliobiology (not vendored here).

For every symmetric rule we used, grow it from a single colour-1 cell in both engines and compare
  * lifetime (their `lifetime`, max_steps = 1500, our cap) and
  * the whole space-time grid, cell for cell (their `grow` vs our `grid_of`).
Rules: the 79 evolved champions and the unselected long-lived rules from both random searches.

Part 2 evolves independent lineages with THEIR `evolve` (fitness = lifetime, cap 1500, 2000 steps)
and compares the distribution of final lifetimes with our sweep's symmetric lineages. Their random
number stream differs from ours, so lineages are not expected to match one by one.

Run from the repository root:
  uv run --with numpy==2.5.5 --with scipy==1.18.1 --with pillow==13.0.0 --with matplotlib \
      python3 ports/crosscheck_shimmeringvoid.py
Writes ports/crosscheck_shimmeringvoid.json.
"""
import json, pathlib, sys, time
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT.parent / "external" / "ruliobiology"))
import rulioorganism_reanalysis as R  # noqa: E402
import ruliobiology.ca1d as sv  # noqa: E402

CAP = 1500
R.compile_engine()


def ours(lut):
    g, dead = R.grid_of(np.asarray(lut, np.uint8), CAP)
    return g, dead


def theirs(lut):
    rule = sv.Rule(np.asarray(lut, np.uint8), 5)
    life = sv.lifetime(rule, max_steps=CAP, engine="numpy")
    g = sv.grow(rule, max_steps=CAP)
    return life, g


rules = [("champion", f"sweep seed {m['seed']}", R.T2O_lut(m["genome"]))
         for m in R.PILOT["records"]["evolved_sym_long"]]
for f in ["studies/rulioorganism_2afc_v3/design/unselected_long_lived.jsonl",
          "studies/rulioorganism_2afc_v3/design/unselected_long_lived_30M.jsonl"]:
    for line in open(ROOT / f):
        h = json.loads(line)
        rules.append(("unselected", f"search seed {h['seed']}", np.array(h["genome"], np.uint8)[R.T2O]))

t0 = time.time(); res = {"champion": [0, 0, 0], "unselected": [0, 0, 0]}; mism = []
seen = set()
for kind, src, lut in rules:
    key = bytes(np.asarray(lut, np.uint8))
    if key in seen: continue
    seen.add(key)
    (g1, dead1), (life2, g2) = ours(lut), theirs(lut)
    # our grid: one row per generation while alive (row 0 = seed); lifetime = number of rows
    life1 = g1.shape[0] if dead1 else 0
    same_grid = g1.shape == g2.shape and bool((g1 == g2).all())
    res[kind][0] += 1; res[kind][1] += int(life1 == life2); res[kind][2] += int(same_grid)
    if life1 != life2 or not same_grid:
        mism.append({"kind": kind, "source": src, "our_rows": int(g1.shape[0]), "their_lifetime": int(life2),
                     "our_shape": list(g1.shape), "their_shape": list(g2.shape)})
part1 = {k: {"rules": v[0], "lifetime_equal": v[1], "grid_identical": v[2]} for k, v in res.items()}
part1["mismatches"] = mism[:20]; part1["seconds"] = round(time.time() - t0, 1)
print(json.dumps(part1, indent=1))

# part 2: their evolution, our settings
t0 = time.time(); N = int(sys.argv[1]) if len(sys.argv) > 1 else 40
finals = []
for s in range(N):
    ev = sv.evolve(steps=2000, seed=10_000 + s, max_steps=CAP) if "max_steps" in sv.evolve.__code__.co_varnames \
        else sv.evolve(steps=2000, seed=10_000 + s)
    finals.append(int(ev.fitness))
part2 = {"lineages": N, "their_final_lifetimes": sorted(finals), "their_median": float(np.median(finals)),
         "their_ge_300": sum(f >= 300 for f in finals), "seconds": round(time.time() - t0, 1)}
print(json.dumps(part2, indent=1))
json.dump({"external_repo": "shimmeringvoid/ruliobiology@1197250", "cap": CAP, "part1_same_rules": part1,
           "part2_their_evolution": part2}, open(ROOT / "ports" / "crosscheck_shimmeringvoid.json", "w"), indent=1)
