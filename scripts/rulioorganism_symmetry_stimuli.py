#!/usr/bin/env python3
# /// script
# requires-python = ">=3.13"
# dependencies = ["numpy==2.5.5", "scipy==1.18.1", "pillow==13.0.0", "pandas"]
# ///
"""Symmetry check: stimuli and trial lists.

Question: holding evolution, lifetime and size fixed, do people prefer mirror-symmetric organisms?
  symmetric   the 79 evolved champions (rules symmetric by construction, as in Wolfram's setup)
  asymmetric  champions evolved by the same procedure with symmetry switched off
              (rulioorganism_reanalysis.evolve over all 124 non-void neighbourhoods, seeds 100001-100100,
              2000 mutations, cap 1500), 3000 lineages (seeds 100001-103000), keeping those that live >= 300 steps
              and die within the cap. Asymmetric champions are sparser on average, so many lineages are
              needed to find enough that match the symmetric ones on ink.
Each asymmetric champion is matched 1:1 to a symmetric champion on lifetime first, then width and ink
(optimal assignment, weights 4/2/4 on log lifetime, log width, ink). The 40 closest pairs are used.

Display: identical to the v4 pilot (colour, whole life, area-averaged into a 400 x 900 plate).

Lists: 4 x 24 trials = 20 symmetry trials (sides 10/10) + 2 retests (sides swapped) + 2 catch.
Lists 0 and 2 show pairs 0-19 of a shuffled order, lists 1 and 3 pairs 20-39; each pair is shown in
two lists, on opposite sides.

Writes studies/rulioorganism_symmetry/stimuli/{plates/, manifest.csv, pairs.csv, balance.json, preview.png}
and studies/rulioorganism_symmetry/trials/list_XX/{trial_key.csv, taskbuilder_dataset.json (not committed)}.
"""
import base64, csv, hashlib, io, json, pathlib, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image, ImageDraw
from scipy.optimize import linear_sum_assignment

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import rulioorganism_reanalysis as R  # noqa: E402

ST = ROOT / "studies/rulioorganism_symmetry"; STIM = ST / "stimuli"; (STIM / "plates").mkdir(parents=True, exist_ok=True)
CAP, PW, PH, GAP, N_PAIRS, SEED = 1500, 400, 900, 48, 40, 20261215
PALETTE = np.array([[255, 255, 255], [15, 206, 172], [124, 77, 251], [249, 202, 6], [238, 80, 7]], np.uint8)


def render(g):
    h, w = g.shape; s = min(PH / h, PW / w)
    tw, th = max(1, round(w * s)), max(1, round(h * s))
    im = Image.fromarray(PALETTE[g]).resize((tw, th), Image.BOX if s < 1 else Image.NEAREST)
    plate = Image.new("RGB", (PW, PH), "white"); plate.paste(im, ((PW - tw) // 2, (PH - th) // 2))
    return plate, s


def main():
    R.compile_engine()
    sym = []
    for i, m in enumerate(R.PILOT["records"]["evolved_sym_long"]):
        g, dead = R.grid_of(R.T2O_lut(m["genome"]), CAP); assert dead
        sym.append({"name": f"sym_{i:02d}", "source": f"sweep seed {m['seed']}", "g": g})
    jobs = [(s + 100000, np.arange(125), 2000, CAP) for s in range(1, 3001)]
    with ProcessPoolExecutor() as ex:
        out = list(ex.map(R.evolve, jobs, chunksize=5))
    asym = []
    for (seed, *_), (fit, lut) in zip(jobs, out):
        if fit >= 300:
            g, dead = R.grid_of(np.array(lut, np.uint8), CAP)
            if dead: asym.append({"source": f"asymmetric evolve seed {seed}", "g": g})
    for s in sym + asym:
        s["L"], s["W"] = s["g"].shape; s["ink"] = float((s["g"] > 0).mean())
        s["mirror"] = float(np.mean(s["g"] == s["g"][:, ::-1]))
    X = lambda S: np.array([[np.log(s["L"]), np.log(s["W"]), s["ink"]] for s in S])
    A, B = X(asym), X(sym); sd = np.vstack([A, B]).std(0); wts = np.array([4.0, 2.0, 4.0])
    C = ((((A[:, None] - B[None]) / sd) ** 2) * wts).sum(-1)
    r, c = linear_sum_assignment(C)
    cand = sorted(zip(r, c), key=lambda ij: C[ij])[:N_PAIRS]
    pairs, used_s, used_a = [], [], []
    for n, (i, j) in enumerate(cand):
        a, s = asym[i], sym[j]; a["name"] = f"asym_{n:02d}"
        pairs.append({"pair": n, "symmetric": s["name"], "asymmetric": a["name"], "L_ratio": round(a["L"] / s["L"], 3),
                      "W_ratio": round(a["W"] / s["W"], 3), "distance": round(float(np.sqrt(C[i, j])), 3)})
        used_s.append(s); used_a.append(a)
    smd = lambda k: round(float((np.mean([x[k] for x in used_a]) - np.mean([x[k] for x in used_s]))
                                / np.sqrt((np.var([x[k] for x in used_a]) + np.var([x[k] for x in used_s])) / 2)), 2)
    balance = {"asymmetric_available": len(asym), "pairs": len(pairs),
               "smd_asym_minus_sym": {k: smd(k) for k in ("L", "W", "ink", "mirror")},
               "max_lifetime_ratio_off_by": round(max(abs(np.log(p["L_ratio"])) for p in pairs), 3),
               "mirror_mean": {"symmetric": round(np.mean([x["mirror"] for x in used_s]), 3),
                               "asymmetric": round(np.mean([x["mirror"] for x in used_a]), 3)}}
    rows = []
    for s in used_s + used_a:
        plate, sc = render(s["g"]); plate.save(STIM / "plates" / f"{s['name']}.png", optimize=True)
        rows.append({"plate": s["name"], "group": "symmetric" if s["name"].startswith("sym") else "asymmetric",
                     "source": s["source"], "lifetime": s["L"], "width": s["W"], "ink": round(s["ink"], 4),
                     "mirror": round(s["mirror"], 3), "scale_px_per_cell": round(sc, 3)})
    for name, recs in (("manifest.csv", rows), ("pairs.csv", pairs)):
        with open(STIM / name, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(recs[0])); w.writeheader(); w.writerows(recs)
    h = hashlib.sha256(b"".join((STIM / "plates" / f"{x['plate']}.png").read_bytes() for x in rows)).hexdigest()
    balance["plate_set_sha256"] = h
    json.dump(balance, open(STIM / "balance.json", "w"), indent=1)
    prev = Image.new("RGB", (8 * (PW // 2 + 12), PH // 2), (200, 200, 200))
    for k, p in enumerate(pairs[:: len(pairs) // 4][:4]):
        for m, nm in enumerate((p["symmetric"], p["asymmetric"])):
            prev.paste(Image.open(STIM / "plates" / f"{nm}.png").resize((PW // 2, PH // 2), Image.BOX), ((2 * k + m) * (PW // 2 + 12), 0))
    prev.save(STIM / "preview.png")

    # ---- trial lists
    blank = Image.new("RGB", (PW, PH), "white"); cache = {}
    img = lambda n: blank if n == "catch_blank" else cache.setdefault(n, Image.open(STIM / "plates" / f"{n}.png").convert("RGB"))
    def uri(l, r):
        im = Image.new("RGB", (2 * PW + GAP, PH), "white"); im.paste(img(l), (0, 0)); im.paste(img(r), (PW + GAP, 0))
        d = ImageDraw.Draw(im)
        for x0 in (0, PW + GAP): d.rectangle([x0, 0, x0 + PW - 1, PH - 1], outline=(200, 200, 200), width=2)
        b = io.BytesIO(); im.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(b, "PNG", optimize=True)
        return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()
    rng = np.random.default_rng(SEED); order = list(rng.permutation(len(pairs))); summary = []
    firstside = {}
    for k in range(4):
        idx = order[(k % 2) * 20:(k % 2) * 20 + 20]
        if k < 2:
            flip = rng.permutation([0, 1] * 10); firstside.update({int(i): int(f) for i, f in zip(idx, flip)})
        trials = []
        for i in idx:
            p = pairs[int(i)]; symleft = firstside[int(i)] if k < 2 else 1 - firstside[int(i)]
            trials.append(("symmetry", p["symmetric"], p["asymmetric"]) if symleft else ("symmetry", p["asymmetric"], p["symmetric"]))
        trials = [trials[j] for j in rng.permutation(len(trials))]
        for _, l, r in [trials[j] for j in rng.choice(10, 2, replace=False)]:
            trials.insert(int(rng.integers(14, len(trials) + 1)), ("retest", r, l))
        others = [x["plate"] for x in rows if x["plate"] not in {t[1] for t in trials} | {t[2] for t in trials}]
        for lo in (3, 14):
            c = str(rng.choice(others)); t = ("catch", "catch_blank", c) if rng.random() < .5 else ("catch", c, "catch_blank")
            trials.insert(int(rng.integers(lo, lo + 6)), t)
        d = ST / "trials" / f"list_{k:02d}"; d.mkdir(parents=True, exist_ok=True); key, data = [], []
        for n, (kind, l, r) in enumerate(trials, 1):
            tid = f"S{k:02d}t{n:03d}"
            key.append({"list": k, "trial_id": tid, "order": n, "kind": kind, "left": l, "right": r,
                        "expected": ("right" if l == "catch_blank" else "left") if kind == "catch" else ""})
            data.append({"trial_id": tid, "Pair": uri(l, r)})
        with open(d / "trial_key.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(key[0])); w.writeheader(); w.writerows(key)
        (d / "taskbuilder_dataset.json").write_text(json.dumps(data))
        summary.append({"list": k, "trials": len(key),
                        "sym_left": sum(t["kind"] == "symmetry" and t["left"].startswith("sym_") for t in key),
                        "dataset_sha256": hashlib.sha256((d / "taskbuilder_dataset.json").read_bytes()).hexdigest(),
                        "dataset_mb": round((d / "taskbuilder_dataset.json").stat().st_size / 1e6, 2)})
    (ST / "trials" / "lists_summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(balance, indent=1)); print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
