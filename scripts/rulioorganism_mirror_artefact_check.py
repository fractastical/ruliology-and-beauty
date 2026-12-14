#!/usr/bin/env python3
# /// script
# requires-python = ">=3.13"
# dependencies = ["numpy==2.5.5", "pillow==13.0.0"]
# ///
"""Stage 3 check: do edited plates show more long straight single-colour vertical runs than originals?

For each plate, the longest vertical run of identical non-white pixels, as a share of plate height.
Writes studies/rulioorganism_symmetry/stage3_mirror/data/artefact_check.json.
"""
import glob, json
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
S = ROOT / "studies/rulioorganism_symmetry/stage3_mirror"


def longest_run(p):
    a = np.asarray(Image.open(p).convert("RGB")).astype(int)
    ink = a.min(2) < 235
    same = (a[1:] == a[:-1]).all(2) & ink[1:] & ink[:-1]
    best = 0
    for x in range(a.shape[1]):
        run = 0
        for v in same[:, x]:
            run = run + 1 if v else 0
            best = max(best, run)
    return best / a.shape[0]


out = {}
for pre in ["asym_shift", "sym_champ", "asym_orig", "sym_mirror"]:
    v = [longest_run(p) for p in sorted(glob.glob(str(S / "stimuli/plates" / f"{pre}_*.png")))]
    out[pre] = {"n": len(v), "median": round(float(np.median(v)), 3), "max": round(max(v), 3),
                "n_over_0.1_height": int(sum(x > 0.1 for x in v))}
json.dump(out, open(S / "data/artefact_check.json", "w"), indent=1)
print(json.dumps(out, indent=1))
