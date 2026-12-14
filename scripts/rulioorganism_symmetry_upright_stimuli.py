#!/usr/bin/env python3
# /// script
# requires-python = ">=3.13"
# dependencies = ["numpy==2.5.5", "scipy==1.18.1", "pillow==13.0.0", "pandas"]
# ///
"""Symmetry check, stage 2 (Amendment 2): symmetric vs UPRIGHT asymmetric organisms.

Same pool and procedure as rulioorganism_symmetry_stimuli.py (3000 asymmetric lineages, seeds
100001-103000), but only asymmetric organisms that barely lean are eligible: the centre of each row,
fitted by a straight line over the whole life, drifts sideways by less than 0.5 of the organism's
mean row width. Each is matched 1:1 to a symmetric champion on lifetime, width and ink (weights 3/8/3: upright asymmetric organisms are narrow, so width is weighted most);
the 40 closest pairs are used.

Lists: 2 x 24 trials = 20 symmetry trials (symmetric side 10/10) + 2 retests + 2 catch; the two
lists show different pairs, so every pair is rated by one list.
Writes studies/rulioorganism_symmetry/stage2_upright/{stimuli/..., trials/list_0X/...}.
"""
import base64, csv, hashlib, io, json, pathlib, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image, ImageDraw
from scipy.optimize import linear_sum_assignment

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import rulioorganism_reanalysis as R  # noqa: E402
from rulioorganism_symmetry_stimuli import render, PW, PH, GAP, CAP  # noqa: E402

ST = ROOT / "studies/rulioorganism_symmetry/stage2_upright"; STIM = ST / "stimuli"
(STIM / "plates").mkdir(parents=True, exist_ok=True)
N_PAIRS, SEED, MAX_DRIFT = 40, 20261216, 0.5


def lean(g):
    m = g > 0; h = m.shape[0]; ys = np.arange(h); x = np.arange(m.shape[1]); ok = m.any(1)
    c = np.array([(x * r).sum() / r.sum() if r.any() else np.nan for r in m])
    span = np.array([np.ptp(np.nonzero(r)[0]) + 1 if r.any() else np.nan for r in m])
    return float(abs(np.polyfit(ys[ok], c[ok], 1)[0] * h) / np.nanmean(span))


def main():
    R.compile_engine()
    sym = []
    for i, m in enumerate(R.PILOT["records"]["evolved_sym_long"]):
        g, dead = R.grid_of(R.T2O_lut(m["genome"]), CAP); assert dead
        sym.append({"name": f"sym_{i:02d}", "source": f"sweep seed {m['seed']}", "g": g})
    jobs = [(s + 100000, np.arange(125), 2000, CAP) for s in range(1, 3001)]
    with ProcessPoolExecutor() as ex:
        out = list(ex.map(R.evolve, jobs, chunksize=20))
    asym, n_all = [], 0
    for (seed, *_), (fit, lut) in zip(jobs, out):
        if fit >= 300:
            g, dead = R.grid_of(np.array(lut, np.uint8), CAP)
            if dead:
                n_all += 1; d = lean(g)
                if d < MAX_DRIFT: asym.append({"source": f"asymmetric evolve seed {seed}", "g": g, "drift": d})
    for s in sym + asym:
        s["L"], s["W"] = s["g"].shape; s["ink"] = float((s["g"] > 0).mean())
        s["mirror"] = float(np.mean(s["g"] == s["g"][:, ::-1])); s.setdefault("drift", lean(s["g"]))
    X = lambda S: np.array([[np.log(s["L"]), np.log(s["W"]), s["ink"]] for s in S])
    A, B = X(asym), X(sym); sd = np.vstack([A, B]).std(0)
    C = ((((A[:, None] - B[None]) / sd) ** 2) * np.array([3.0, 8.0, 3.0])).sum(-1)
    r, c = linear_sum_assignment(C)
    cand = sorted(zip(r, c), key=lambda ij: C[ij])[:N_PAIRS]
    pairs, us, ua = [], [], []
    for n, (i, j) in enumerate(cand):
        a, s = asym[i], sym[j]; a["name"] = f"upright_{n:02d}"
        pairs.append({"pair": n, "symmetric": s["name"], "asymmetric": a["name"], "L_ratio": round(a["L"] / s["L"], 3),
                      "W_ratio": round(a["W"] / s["W"], 3), "asym_drift_widths": round(a["drift"], 3),
                      "distance": round(float(np.sqrt(C[i, j])), 3)})
        us.append(s); ua.append(a)
    smd = lambda k: round(float((np.mean([x[k] for x in ua]) - np.mean([x[k] for x in us]))
                                / np.sqrt((np.var([x[k] for x in ua]) + np.var([x[k] for x in us])) / 2)), 2)
    bal = {"asymmetric_alive_300_1500": n_all, "upright_eligible": len(asym), "pairs": len(pairs),
           "smd_asym_minus_sym": {k: smd(k) for k in ("L", "W", "ink", "mirror")},
           "max_lifetime_ratio_off_by": round(max(abs(np.log(p["L_ratio"])) for p in pairs), 3),
           "asym_drift_widths_median": round(float(np.median([a["drift"] for a in ua])), 3),
           "mirror_mean": {"symmetric": round(np.mean([x["mirror"] for x in us]), 3), "asymmetric": round(np.mean([x["mirror"] for x in ua]), 3)}}
    rows = []
    for s in us + ua:
        plate, sc = render(s["g"]); plate.save(STIM / "plates" / f"{s['name']}.png", optimize=True)
        rows.append({"plate": s["name"], "group": "symmetric" if s["name"].startswith("sym_") else "upright_asymmetric",
                     "source": s["source"], "lifetime": s["L"], "width": s["W"], "ink": round(s["ink"], 4),
                     "mirror": round(s["mirror"], 3), "drift_widths": round(s["drift"], 3), "scale_px_per_cell": round(sc, 3)})
    for name, recs in (("manifest.csv", rows), ("pairs.csv", pairs)):
        with open(STIM / name, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(recs[0])); w.writeheader(); w.writerows(recs)
    bal["plate_set_sha256"] = hashlib.sha256(b"".join((STIM / "plates" / f"{x['plate']}.png").read_bytes() for x in rows)).hexdigest()
    json.dump(bal, open(STIM / "balance.json", "w"), indent=1)
    prev = Image.new("RGB", (8 * (PW // 2 + 12), PH // 2), (200, 200, 200))
    for k, p in enumerate(pairs[:: len(pairs) // 4][:4]):
        for m, nm in enumerate((p["symmetric"], p["asymmetric"])):
            prev.paste(Image.open(STIM / "plates" / f"{nm}.png").resize((PW // 2, PH // 2), Image.BOX), ((2 * k + m) * (PW // 2 + 12), 0))
    prev.save(STIM / "preview.png")

    blank = Image.new("RGB", (PW, PH), "white"); cache = {}
    img = lambda n: blank if n == "catch_blank" else cache.setdefault(n, Image.open(STIM / "plates" / f"{n}.png").convert("RGB"))
    def uri(l, r_):
        im = Image.new("RGB", (2 * PW + GAP, PH), "white"); im.paste(img(l), (0, 0)); im.paste(img(r_), (PW + GAP, 0))
        d = ImageDraw.Draw(im)
        for x0 in (0, PW + GAP): d.rectangle([x0, 0, x0 + PW - 1, PH - 1], outline=(200, 200, 200), width=2)
        b = io.BytesIO(); im.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(b, "PNG", optimize=True)
        return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()
    rng = np.random.default_rng(SEED); order = list(rng.permutation(len(pairs))); summary = []
    for k in range(2):
        idx = order[k * 20:k * 20 + 20]; flip = rng.permutation([0, 1] * 10)
        trials = [("symmetry", pairs[int(i)]["symmetric"], pairs[int(i)]["asymmetric"]) if f else
                  ("symmetry", pairs[int(i)]["asymmetric"], pairs[int(i)]["symmetric"]) for i, f in zip(idx, flip)]
        trials = [trials[j] for j in rng.permutation(len(trials))]
        for _, l, r_ in [trials[j] for j in rng.choice(10, 2, replace=False)]:
            trials.insert(int(rng.integers(14, len(trials) + 1)), ("retest", r_, l))
        others = [x["plate"] for x in rows if x["plate"] not in {t[1] for t in trials} | {t[2] for t in trials}]
        for lo in (3, 14):
            c_ = str(rng.choice(others)); t = ("catch", "catch_blank", c_) if rng.random() < .5 else ("catch", c_, "catch_blank")
            trials.insert(int(rng.integers(lo, lo + 6)), t)
        d = ST / "trials" / f"list_{k:02d}"; d.mkdir(parents=True, exist_ok=True); key, data = [], []
        for n, (kind, l, r_) in enumerate(trials, 1):
            tid = f"U{k:02d}t{n:03d}"
            key.append({"list": k, "trial_id": tid, "order": n, "kind": kind, "left": l, "right": r_,
                        "expected": ("right" if l == "catch_blank" else "left") if kind == "catch" else ""})
            data.append({"trial_id": tid, "Pair": uri(l, r_)})
        with open(d / "trial_key.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(key[0])); w.writeheader(); w.writerows(key)
        (d / "taskbuilder_dataset.json").write_text(json.dumps(data))
        summary.append({"list": k, "trials": len(key), "sym_left": sum(t["kind"] == "symmetry" and t["left"].startswith("sym_") for t in key),
                        "dataset_sha256": hashlib.sha256((d / "taskbuilder_dataset.json").read_bytes()).hexdigest(),
                        "dataset_mb": round((d / "taskbuilder_dataset.json").stat().st_size / 1e6, 2)})
    (ST / "trials" / "lists_summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(bal, indent=1)); print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
