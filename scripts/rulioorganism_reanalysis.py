#!/usr/bin/env python3
# /// script
# requires-python = ">=3.13"
# dependencies = ["numpy==2.5.5", "scipy==1.18.1", "pillow==13.0.0"]
# ///
"""Reanalysis for "Ruliology and Beauty" after adversarial review v1.

Self-contained: needs the pinned packages above, a C compiler (cc), and files in this repository.
    uv run scripts/rulioorganism_reanalysis.py
Writes data/rulioorganism_reanalysis.json.

Sections: human_v1, plate_predictors, human_v2 (first showings only; retests are reliability only),
lifetime_controls (is it symmetry, or the number of mutable sites?), geometry_controls,
compression (Delta K recomputed without the external metrics package), plate_checks (what the
displayed plates actually preserve).

Delta K in the original sweep: the external package defines high-order entropy HOE = H - KC/n, where KC
is the best overhead-corrected DEFLATE/bzip2/LZMA size. The sweep sets k = H - HOE = KC/n and reports
k(scramble) - k(original), i.e. compressed bits per cell of one micro-scramble minus the original.
"""
import bz2, csv, ctypes, json, lzma, math, os, pathlib, subprocess, tempfile, zlib
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image
from scipy import ndimage, stats

ROOT = pathlib.Path(__file__).resolve().parent.parent
PILOT = json.loads((ROOT / "data/rulioorganism_aesthetics_pilot.json").read_text())
SEED, M64 = 20261211, (1 << 64) - 1

# ---------------------------------------------------------------- engine
_tmp = pathlib.Path(tempfile.gettempdir()) / "rulio_fast_reanalysis.so"
def _lib():
    if not _tmp.exists():
        raise RuntimeError("engine not compiled")
    lib = ctypes.CDLL(str(_tmp)); lib.develop_fast.restype = None
    return lib
def compile_engine():
    subprocess.run(["cc", "-O3", "-shared", "-fPIC", "-o", str(_tmp), str(ROOT / "scripts/_rulio_fast.c")], check=True)

def splitmix(s):
    s = (s + 0x9E3779B97F4A7C15) & M64; z = s
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & M64
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & M64
    return (z ^ (z >> 31)) & M64, s

def orbit_table():
    t = np.zeros(125, int)
    for l in range(5):
        for c in range(5):
            for r in range(5):
                a, b = min(l, r), max(l, r)
                t[l*25 + c*5 + r] = sum(5*(5-k) for k in range(a)) + c*(5-a) + (b-a)
    return t
T2O = orbit_table()

def fitness(lib, lut, cap):
    used = np.zeros(125, np.uint8); lut = np.ascontiguousarray(lut, np.uint8)
    t, n, w = ctypes.c_int(), ctypes.c_int(), ctypes.c_int()
    lib.develop_fast(lut.ctypes.data_as(ctypes.c_void_p), cap, ctypes.c_uint8(1), ctypes.byref(t), ctypes.byref(n),
                     ctypes.byref(w), used.ctypes.data_as(ctypes.c_void_p))
    return (n.value if t.value else 0), used.astype(bool)

def evolve(args):
    """Ratchet search over classes of neighbourhoods; `table` maps 125 triples to classes (class 0 = void)."""
    seed, table, n_mut, cap = args
    lib, rng, k = _lib(), seed & M64, int(table.max())
    g = np.zeros(k + 1, np.uint8); fit, used = fitness(lib, g[table], cap); coding = set(table[used].tolist())
    for _ in range(n_mut):
        r1, s = splitmix(rng); r2, rng = splitmix(s)
        o = 1 + r1 % k; new = g.copy(); new[o] = (int(g[o]) + 1 + r2 % 4) % 5
        if o in coding:
            m, u = fitness(lib, new[table], cap)
            if m > 0 and m >= fit:
                g, fit, coding = new, m, set(table[u].tolist())
        else:
            g = new
    return fit, g[table].tolist()

def grid_of(lut, cap):
    cells, off, st = np.array([1], np.uint8), 0, []
    for t in range(cap + 1):
        if cells.size == 0: break
        st.append((off, cells))
        if t == cap: break
        p = np.zeros(cells.size + 4, int); p[2:-2] = cells
        nx = lut[p[:-2]*25 + p[1:-1]*5 + p[2:]]; nz = np.flatnonzero(nx)
        if nz.size == 0: break
        off += int(nz[0]) - 1; cells = nx[nz[0]:nz[-1]+1].astype(np.uint8)
    lo = min(o for o, _ in st); hi = max(o + c.size for o, c in st)
    g = np.zeros((len(st), hi - lo), np.uint8)
    for y, (o, c) in enumerate(st): g[y, o-lo:o-lo+c.size] = c
    return g, len(st) <= cap

def lifetime_controls():
    asym = np.arange(125)
    rng = np.random.default_rng(SEED); seeds = range(1, 101)
    def random_table():  # 74 non-void classes with the same class sizes as reflection orbits, but random members
        sizes = [int((T2O == o).sum()) for o in range(1, 75)]
        perm = rng.permutation(np.arange(1, 125)); t = np.zeros(125, int); i = 0
        for c, n in enumerate(sizes, 1):
            t[perm[i:i+n]] = c; i += n
        return t
    jobs = {"symmetric_74_sites": [(s, T2O, 2000, 1500) for s in seeds],
            "asymmetric_124_sites": [(s + 100000, asym, 2000, 1500) for s in seeds],
            "asymmetric_124_sites_same_mutations_per_site": [(s + 100000, asym, 3351, 1500) for s in seeds],
            "random_grouping_74_sites": [(s + 200000, random_table(), 2000, 1500) for s in seeds]}
    res, luts = {}, {}
    with ProcessPoolExecutor() as ex:
        for k, j in jobs.items():
            out = list(ex.map(evolve, j, chunksize=5)); res[k] = [o[0] for o in out]; luts[k] = out
    s = res["symmetric_74_sites"]
    # the 3,351-mutation arm continues the same seeds (s+100000) as the 2,000-mutation arm: paired change
    a0, a1 = np.array(res["asymmetric_124_sites"]), np.array(res["asymmetric_124_sites_same_mutations_per_site"])
    paired = {"rise": int((a1 > a0).sum()), "tie": int((a1 == a0).sum()), "fall": int((a1 < a0).sum()),
              "wilcoxon_p": float(stats.wilcoxon(a1 - a0).pvalue) if (a1 != a0).any() else 1.0}
    summ = {k: {"median": float(np.median(v)), "n_ge_300": int(sum(x >= 300 for x in v)), "values": [int(x) for x in v],
                "mw_p_vs_symmetric": float(stats.mannwhitneyu(s, v).pvalue),
                "cliffs_delta_sym_minus": float(2*stats.mannwhitneyu(s, v).statistic/1e4 - 1)} for k, v in res.items()}
    summ["asymmetric_same_seeds_2000_to_3351"] = paired
    return summ, luts

# ---------------------------------------------------------------- geometry
def alpha(occ, cap=512):
    h, w = occ.shape
    if min(h, w) < 16: return float("nan")
    side = min(max(h, w), cap) if cap else max(h, w)
    img = occ[:side].astype(float)
    if w > side: img = img[:, (w-side)//2:(w-side)//2+side]
    c = np.zeros((side, side)); y, x = (side-img.shape[0])//2, (side-img.shape[1])//2
    c[y:y+img.shape[0], x:x+img.shape[1]] = img; c -= c.mean()
    amp = np.abs(np.fft.fftshift(np.fft.fft2(c * np.outer(np.hanning(side), np.hanning(side)))))
    yy, xx = np.indices(c.shape); r = np.round(np.hypot(yy-side//2, xx-side//2)).astype(int)
    f = np.arange(2, min(side//4, 64) + 1)
    if f.size < 5: return float("nan")
    n = np.bincount(r.ravel()); ra = np.bincount(r.ravel(), amp.ravel())[f] / n[f]
    return float(-stats.linregress(np.log10(f), np.log10(np.maximum(ra, 1e-12))).slope)

def fill_rows(occ):
    out = occ.copy()
    for y in range(len(occ)):
        x = np.flatnonzero(occ[y])
        if x.size: out[y, x[0]:x[-1]+1] = True
    return out

def row_gap(occ):
    f = fill_rows(occ).sum(); return float((f - occ.sum()) / f)

def hole_fraction(occ):
    """Share of the filled shape that is truly enclosed void (4-connected background, 8-connected tissue)."""
    holes = ndimage.binary_fill_holes(occ) & ~occ
    return float(holes.sum() / (holes.sum() + occ.sum()))

def row_shuffle(g, rng):
    out = g.copy()
    for y in range(len(g)):
        x = np.flatnonzero(g[y])
        if x.size: rng.shuffle(out[y, x[0]:x[-1]+1])
    return out

def geometry_controls(luts):
    rng = np.random.default_rng(SEED)
    champs = [grid_of(T2O_lut(r["genome"]), 1500)[0] for r in PILOT["records"]["evolved_sym_long"]]
    asy = [grid_of(np.array(l), 1500)[0] for f, l in luts["asymmetric_124_sites"] if f >= 300]
    c3, n_try = [], 0   # symmetric random rules still alive at 500, NO damage / entropy / width screen
    while len(c3) < 79:
        n_try += 1; g = rng.integers(0, 5, 75); g[0] = 0
        x, dead = grid_of(g[T2O], 500)
        if not dead: c3.append(x)
    S = {"champions": champs, "champion_outline_filled_solid": [fill_rows(g > 0) for g in champs],
         "champion_row_span_shuffle": [row_shuffle(g, rng) for g in champs],
         "asymmetric_champions": asy, "alive_at_500_unscreened": c3}
    out = {"unscreened_rules_tried": n_try, "compression": compression(S)}
    vals = {}
    for k, gs in S.items():
        a = np.array([alpha(g > 0) for g in gs]); a = a[~np.isnan(a)]
        rg = [row_gap(g > 0) for g in gs]; hf = [hole_fraction(g > 0) for g in gs]; vals[k] = (a, rg, hf)
        out[k] = {"n": len(gs), "alpha_values": [round(float(v), 4) for v in a], "n_alpha": int(a.size), "alpha_mean": float(a.mean()), "alpha_sd": float(a.std(ddof=1)),
                  "alpha_in_1.0_1.3": float(np.mean((a >= 1) & (a <= 1.3))), "alpha_in_0.95_1.35": float(np.mean((a >= .95) & (a <= 1.35))),
                  "row_gap_mean": float(np.mean(rg)), "enclosed_hole_mean": float(np.mean(hf)),
                  "median_height": float(np.median([len(g) for g in gs])), "median_width": float(np.median([g.shape[1] for g in gs]))}
    full = np.array([alpha(g > 0, None) for g in champs])
    out["champions"]["alpha_uncropped_mean"] = float(full.mean()); out["champions"]["n_taller_than_512"] = int(sum(len(g) > 512 for g in champs))
    out["champions"]["alpha_uncropped_in_0.95_1.35"] = float(np.mean((full >= .95) & (full <= 1.35)))
    for k in ("asymmetric_champions", "alive_at_500_unscreened"):
        out[k]["hole_mw_p_vs_champions"] = float(stats.mannwhitneyu(vals["champions"][2], vals[k][2]).pvalue)
        out[k]["alpha_mw_p_vs_champions"] = float(stats.mannwhitneyu(vals["champions"][0], vals[k][0]).pvalue)
    return out

def kc_bits(g):
    b = np.ascontiguousarray(g, np.uint8).tobytes()
    return 8 * min(len(zlib.compress(b, 9)), len(bz2.compress(b, 9)), len(lzma.compress(b, preset=6))) / len(b)

def delta_k_one(args):
    g, seed = args; rng = np.random.default_rng(seed); g = g[:1500]
    k0, live, d = kc_bits(g), np.flatnonzero(g.ravel()), []
    for _ in range(5):
        s = g.ravel().copy(); s[live] = rng.permutation(s[live]); d.append(kc_bits(s) - k0)
    return k0, float(np.mean(d)), float(np.std(d))

def compression(S):
    out = {"definition": "best of zlib-9, bz2-9, lzma-6 on the raw cell bytes (first 1500 rows); mean over 5 micro-scrambles"}
    with ProcessPoolExecutor() as ex:
        for k in ("champions", "asymmetric_champions", "alive_at_500_unscreened"):
            r = list(ex.map(delta_k_one, [(g, SEED + i) for i, g in enumerate(S[k])]))
            d = np.array([x[1] for x in r])
            out[k] = {"n": len(r), "k_original_mean": float(np.mean([x[0] for x in r])), "delta_k_mean": float(d.mean()), "delta_k_sd": float(d.std(ddof=1)),
                      "positive": int((d > 0).sum()), "mean_sd_across_scrambles": float(np.mean([x[2] for x in r])), "values": [round(float(v), 4) for v in d]}
    for k in ("asymmetric_champions", "alive_at_500_unscreened"):
        out[k]["mw_p_vs_champions"] = float(stats.mannwhitneyu(out["champions"]["values"], out[k]["values"]).pvalue)
    return out

def plate_checks():
    def img(study, pid): return np.asarray(Image.open(ROOT / "studies" / study / "plates" / f"{pid}.png").convert("L")).astype(int)
    def crop(a):
        occ = a < 250; ys, xs = np.nonzero(occ)
        return a[ys.min():ys.max()+1, xs.min():xs.max()+1]
    def holes(occ): return int((ndimage.binary_fill_holes(occ) & ~occ).sum())
    out = {}
    for study, regs in (("rulioorganism_2afc", ("sym_long", "class3", "scrambled", "asym_long")), ("rulioorganism_2afc_v2", ("sym_long", "class3", "scrambled", "asym_long"))):
        man = {m["plate_id"]: m for m in json.loads((ROOT / "studies" / study / "plates_manifest.json").read_text())} if (ROOT / "studies" / study / "plates_manifest.json").exists() else {}
        ids = sorted(f.stem for f in (ROOT / "studies" / study / "plates").glob("*.png"))
        o = {}
        for r in regs:
            P = [i for i in ids if i.rsplit("_", 1)[0] == r]; bi = gr = b1 = 0
            mir = lambda m: np.array_equal(m, m[:, ::-1])
            for i in P:
                a = crop(img(study, i)); bi += mir(a < 250); gr += mir(a)
                b1 += mir(a) or mir(a[:, 1:]) or mir(a[:, :-1])   # an even-width centre crop of an odd-width pattern adds one edge column
            o[r] = {"n": len(P), "binary_mirror_exact": bi, "greyscale_mirror_exact": gr, "greyscale_mirror_up_to_one_edge_column": b1}
            if man and r == "class3" and "cols_shown" in next(iter(man.values())):
                o[r]["cols_shown_480"] = sum(man[i]["cols_shown"] >= 480 for i in P)
            if man and r == "sym_long" and "rows_shown" in next(iter(man.values())):
                o[r]["rows_shown_ge_480"] = sum(man[i]["rows_shown"] >= 480 for i in P)
        if study.endswith("v2"):
            pr = []
            for i in sorted(i for i in ids if i.startswith("scrambled_")):
                a, b = img(study, "sym_long_" + i.rsplit("_", 1)[1]) < 250, img(study, i) < 250
                ends = lambda m: [(np.flatnonzero(r)[[0, -1]] if r.any() else np.array([-1, -1])) for r in m]
                ea, eb = ends(a), ends(b)
                moved = sum(not np.array_equal(x, y) for x, y in zip(ea, eb))
                shift = max(int(np.abs(x - y).max()) for x, y in zip(ea, eb))
                pr.append({"rows_with_moved_edge": moved, "max_edge_shift_px": shift, "holes_original": holes(a), "holes_scramble": holes(b),
                           "row_counts_equal": bool((a.sum(1) == b.sum(1)).all())})
            o["row_span_pairs"] = {"n": len(pr), "row_counts_equal": sum(p["row_counts_equal"] for p in pr),
                                   "rows_with_moved_edge_range": [min(p["rows_with_moved_edge"] for p in pr), max(p["rows_with_moved_edge"] for p in pr)],
                                   "max_edge_shift_px": max(p["max_edge_shift_px"] for p in pr),
                                   "scrambles_with_holes": sum(p["holes_scramble"] > 0 for p in pr),
                                   "hole_ratio_median": float(np.median([p["holes_scramble"] / max(p["holes_original"], 1) for p in pr])), "pairs": pr}
        out[study] = o
    return out

def T2O_lut(genome):
    g = np.array([int(c) for c in genome]); g[0] = 0
    return g[T2O]

def delta_k():
    R = PILOT["records"]; g = lambda k: [m["Delta_K_struct"] for m in R[k]]
    c = g("evolved_sym_long")
    o = {"champions_mean": float(np.mean(c)), "champions_positive": f"{sum(x > 0 for x in c)}/{len(c)}"}
    for k in ("evolved_sym_short", "evolved_asym_long", "unbounded_chaotic"):
        u = stats.mannwhitneyu(c, g(k)); o[k] = {"mean": float(np.mean(g(k))), "p": float(u.pvalue),
                                                "cliffs_delta": float(2*u.statistic/len(c)/len(g(k)) - 1)}
    return o

# ---------------------------------------------------------------- human data
def load(study): return list(csv.DictReader(open(ROOT / "studies" / study / "data/responses.csv")))

def bt(rows, regs):
    i = {r: k for k, r in enumerate(regs)}; W = np.zeros((len(regs),)*2)
    for r in rows:
        a, b = r["chosen_regime"], r["other_regime"]
        if a in i and b in i and a != b: W[i[a], i[b]] += 1
    T, p = W + W.T, np.ones(len(regs))
    for _ in range(2000):
        q = np.maximum(W.sum(1) / (T / (p[:, None] + p[None])).sum(1), 1e-6); q /= np.exp(np.log(q).mean())
        if abs(q - p).max() < 1e-10: break
        p = q
    return W, q

def h2h(rows, a, b):
    d = defaultdict(lambda: [0, 0])
    for r in rows:
        if {r["left_regime"], r["right_regime"]} == {a, b}: d[r["participant"]][r["chosen_regime"] != a] += 1
    # rounded so that equal shares (e.g. +-1/14) tie exactly in the signed-rank test
    f = np.round(np.array([x/(x+y) - .5 for x, y in d.values()]), 12)
    up, dn = int((f > 0).sum()), int((f < 0).sum())
    return {"a": a, "b": b, "wins_a": sum(x for x, _ in d.values()), "wins_b": sum(y for _, y in d.values()),
            "rater_share_a": sorted(float(v + .5) for v in f), "raters_a": up, "raters_b": dn, "raters_tie": len(f) - up - dn,
            "wilcoxon_p": float(stats.wilcoxon(f).pvalue) if f.any() else 1.0,
            "sign_p": float(stats.binomtest(up, up + dn).pvalue)}

def human_v1():
    rows = load("rulioorganism_2afc"); first = [r for r in rows if r["kind"] == "beauty"]
    regs = ["scrambled", "sym_long", "class3", "asym_long", "short_lived"]
    by = defaultdict(list)
    for r in first: by[r["participant"]].append(r)
    ids, rng = sorted(by), np.random.default_rng(SEED)
    def wr(rs):
        W, q = bt(rs, regs); return W.sum(1) / (W.sum(1) + W.sum(0)), q
    W, q = bt(first, regs); w = wr(first)[0]
    B = [wr([r for p in rng.choice(ids, len(ids)) for r in by[p]]) for _ in range(2000)]
    bw, bq = np.array([b[0] for b in B]), np.array([b[1] for b in B]); ci = lambda x: [float(v) for v in np.percentile(x, [2.5, 97.5])]
    pairs = [("sym_long", "asym_long"), ("class3", "asym_long"), ("scrambled", "class3"), ("sym_long", "class3"),
             ("sym_long", "scrambled"), ("sym_long", "short_lived")]
    H = [h2h(first, *p) for p in pairs]
    # multiplicity: see all_pairings() (Holm over all ten pairings); no per-subset Holm here
    same = sum(1 for r in {(r["left"], r["right"]) for r in first} if {x.rsplit("_", 1)[0] for x in r} == {"sym_long", "scrambled"}
               and r[0].rsplit("_", 1)[1] == r[1].rsplit("_", 1)[1])
    return {"n_first_showings": len(first), "cross_regime_first_showings": int(W.sum()),
            "regimes": {r: {"wins": int(W[i].sum()), "n": int(W[i].sum() + W[:, i].sum()), "rate": float(w[i]), "rate_ci": ci(bw[:, i]),
                            "bt": float(q[i]), "bt_ci": ci(bq[:, i])} for i, r in enumerate(regs)},
            "contrasts": H, "same_organism_sym_vs_scrambled_pairs": same}

def all_pairings():
    """Every pairing of the five types, first showings only, Holm over all ten per pilot."""
    regs = ["sym_long", "class3", "scrambled", "asym_long", "short_lived"]
    out = {}
    for study, kind in (("rulioorganism_2afc", "beauty"), ("rulioorganism_2afc_v2", "cross")):
        rows = [r for r in load(study) if r["kind"] == kind]
        H = [h2h(rows, regs[i], regs[j]) for i in range(5) for j in range(i + 1, 5)]
        H = [h for h in H if h["wins_a"] + h["wins_b"]]
        o = np.argsort([h["wilcoxon_p"] for h in H]); run = 0
        for k, j in enumerate(o):
            run = max(run, min(1, H[j]["wilcoxon_p"] * (len(H) - k))); H[j]["holm_p_all_pairings"] = float(run)
        out[study] = H
    return out

def plate_predictors():
    rows = [r for r in load("rulioorganism_2afc") if r["kind"] == "beauty"]
    w, n = defaultdict(int), defaultdict(int)
    for r in rows:
        w[r["chosen_plate"]] += 1; n[r["left"]] += 1; n[r["right"]] += 1
    R = []
    for m in json.loads((ROOT / "studies/rulioorganism_2afc/plates_manifest.json").read_text()):
        pid = m["plate_id"]
        if m["regime"] == "short_lived" or not n[pid]: continue
        occ = np.array(Image.open(ROOT / f"studies/rulioorganism_2afc/plates/{pid}.png").convert("L")) < 250
        def sym(o):
            f = o[:, ::-1]; z = o | f; return float((o[z] == f[z]).mean())
        x = np.flatnonzero(occ.any(0)); box = occ[:, x[0]:x[-1]+1]
        # registered: best agreement over mirror axes within one pixel of the bounding-box axis
        reg = max(sym(box), *(sym(np.pad(box, ((0, 0), (d, 0) if s else (0, d)))) for d in (1, 2) for s in (0, 1)))
        R.append({"pid": pid, "regime": m["regime"], "wr": w[pid]/n[pid], "n": n[pid], "sym_canvas_axis": sym(occ), "sym_registered": reg,
                  "row_gap": row_gap(occ), "enclosed_hole": hole_fraction(occ), "ink": float(occ.mean()), "alpha": alpha(occ)})
    y = np.array([r["wr"] for r in R]); out = {"n_plates": len(R), "mean_showings_per_plate": float(np.mean([r["n"] for r in R])), "spearman": {}}
    S = [r for r in R if r["regime"] != "asym_long"]
    for f in ("sym_canvas_axis", "sym_registered", "row_gap", "enclosed_hole", "ink", "alpha"):
        rho, p = stats.spearmanr([r[f] for r in R], y); xs = [r[f] for r in S]
        rs, ps = stats.spearmanr(xs, [r["wr"] for r in S]) if len(set(xs)) > 1 else (None, None)
        out["spearman"][f] = {"rho": float(rho), "p_unadjusted": float(p), "rho_symmetric_regimes_only": rs if rs is None else float(rs), "p_symmetric_only": ps if ps is None else float(ps)}
    out["sym_registered_by_regime"] = {g: [float(min(v)), float(np.median(v)), float(max(v))] for g in ("sym_long", "scrambled", "class3", "asym_long")
                                       for v in [[r["sym_registered"] for r in R if r["regime"] == g]]}
    return out

def human_v2():
    rows = load("rulioorganism_2afc_v2"); M = [r for r in rows if r["kind"] == "matched"]
    P = sorted({r["participant"] for r in M}); org = lambda r: r["chosen_plate"].rsplit("_", 1)[1]
    O = sorted({org(r) for r in M}); Y = np.full((len(P), len(O)), np.nan)
    for r in M: Y[P.index(r["participant"]), O.index(org(r))] = r["chosen_regime"] == "sym_long"
    assert not np.isnan(Y).any()
    pp, rng = Y.mean(1), np.random.default_rng(SEED)
    two = [Y[np.ix_(rng.integers(0, len(P), len(P)), rng.integers(0, len(O), len(O)))].mean() for _ in range(10000)]
    one = [rng.choice(pp, len(pp)).mean() for _ in range(10000)]
    up, dn = int((pp > .5).sum()), int((pp < .5).sum()); t = stats.ttest_1samp(pp, .5)
    w = stats.wilcoxon(np.round(pp - .5, 12))
    X = [r for r in rows if r["kind"] == "cross"]
    return {"wins": int(Y.sum()), "n": int(Y.size), "participant_rates": sorted(map(float, pp)), "mean": float(pp.mean()),
            "ci_participants": [float(v) for v in np.percentile(one, [2.5, 97.5])], "ci_participants_x_organisms": [float(v) for v in np.percentile(two, [2.5, 97.5])],
            "t": float(t.statistic), "t_p": float(t.pvalue), "wilcoxon_p": float(w.pvalue), "raters_above": up, "raters_below": dn,
            "sign_p": float(stats.binomtest(up, up + dn).pvalue), "organisms_above_half": int((Y.mean(0) > .5).sum()), "n_organisms": len(O),
            "cross_contrasts": [h2h(X, "sym_long", b) for b in ("class3", "asym_long", "scrambled")]}

if __name__ == "__main__":
    compile_engine()
    life, luts = lifetime_controls()
    out = {"seed": SEED, "human_v1": human_v1(), "plate_predictors": plate_predictors(), "human_v2": human_v2(),
           "delta_k": delta_k(), "plate_checks": plate_checks(), "all_pairings": all_pairings(), "lifetime_controls": life, "geometry_controls": geometry_controls(luts)}
    (ROOT / "data/rulioorganism_reanalysis.json").write_text(json.dumps(out, indent=1) + "\n")
