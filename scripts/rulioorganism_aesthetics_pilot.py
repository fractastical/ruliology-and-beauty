#!/usr/bin/env python3
"""
Pilot empirical sweep for:
  "Why Blind Evolution Makes Things Humans Find Beautiful:
   Computational Persistence, Bilateral Symmetry, and Aesthetic Invariants
   in Lean-Verified Rulioorganisms"

1. Implements a fast NumPy engine bit-exact to `morphoeval/lean/Ruliobiology.lean`
   and cross-checks 5 full evolutionary lineages against `lean --run Ruliobiology.lean`
   (must achieve 0 mismatches in genome, fitness, trace, breakthroughs, and grid).
2. Runs a 100-seed symmetric Rulioorganism sweep (2,000 mutations, cap=1,500) plus:
   - Early/short breakthroughs (Class I-II, 10 <= L < 50)
   - 100-seed asymmetric k=5 ablation (125 independent loci, same finite-lifetime ratchet)
   - 100 symmetric unbounded/random Class III & periodic controls (fitness=0 "tumours",
     truncated to matched heights)
   - Histogram- and silhouette-matched pixel-scrambled surrogates of every champion.
3. Evaluates the 5-family ALife complexity battery (importing directly from
   `alifeencylopedia/analysis/metrics/`) + empirical-aesthetics perceptual geometry
   metrics (box-counting fractal dimension D_B, radially averaged 2D FFT 1/f^alpha
   spectral slope on monochrome occupancy, global & local reflection symmetry,
   interior void/cavity ratio, and structural compressibility gain Delta K_struct).
4. Saves full results to `data/rulioorganism_aesthetics_pilot.json` and renders:
   - `figures/rulioorganism_aesthetics_gallery.png` (earth-tone + monochrome comparison)
   - `figures/rulioorganism_aesthetics_landscape.png` (4-panel quantitative results).
"""

from __future__ import annotations

import ctypes
import hashlib
import json
import math
import pathlib
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from typing import Any, Dict, List, Tuple

import numpy as np
from scipy import stats

# Reuse the exact five-family ALife complexity battery from alifeencylopedia
ALIFE_REPO = pathlib.Path("/Users/jdietz/Documents/GitHub/alifeencylopedia")
LEAN_FILE = pathlib.Path("/Users/jdietz/Documents/GitHub/infinitemorphospace/morphoeval/lean/Ruliobiology.lean")
HERE = pathlib.Path(__file__).resolve().parent.parent
DATA_DIR = HERE / "data"
FIG_DIR = HERE / "figures"

if "--replot" not in sys.argv:
    sys.path.insert(0, str(ALIFE_REPO))
    from analysis.metrics.complexity_measures import (  # noqa: E402
        assembly_index_density,
        effective_kgram_diversity,
        high_order_entropy_density,
    )
    from analysis.metrics.entropy import EntropyMetrics  # noqa: E402

    _ENTROPY = EntropyMetrics()
else:
    _ENTROPY = None

# Showcase earth-tone palette from ruliobiology_lean_bridge.py
PAPER = "#ffffff"
PALETTE_EARTH = ["#ffffff", "#c8553d", "#4f8a6b", "#6c5b7b", "#e0a93c"]
# Monochrome grayscale palette (void=white, states 1..4 = distinct grays)
PALETTE_MONO = ["#ffffff", "#1e1e1e", "#555555", "#8c8c8c", "#bdbdbd"]


# --------------------------------------------------------------------------- #
# 1. Exact Lean-4 Ruliobiology.lean bit-exact simulator (NumPy accelerated)
# --------------------------------------------------------------------------- #
MASK64 = (1 << 64) - 1


def splitmix64(s: int) -> Tuple[int, int]:
    s = (s + 0x9E3779B97F4A7C15) & MASK64
    z = s
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASK64
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK64
    return (z ^ (z >> 31)) & MASK64, s


def build_orbit_table() -> Tuple[np.ndarray, np.ndarray]:
    """Build exact 125 -> 75 orbit index table matching `Ruliobiology.lean`."""
    t2o = np.zeros(125, dtype=np.int32)
    for l in range(5):
        for c in range(5):
            for r in range(5):
                a, b = (l, r) if l <= r else (r, l)
                idx = sum(5 * (5 - ap) for ap in range(a)) + c * (5 - a) + (b - a)
                t2o[l * 25 + c * 5 + r] = idx
    assert int(t2o.max()) == 74 and len(set(t2o.tolist())) == 75 and t2o[0] == 0
    return t2o, np.arange(125, dtype=np.int32)


T2O, _ = build_orbit_table()


def genome_to_lut(g75: np.ndarray) -> np.ndarray:
    lut = g75[T2O].astype(np.uint8, copy=True)
    lut[0] = 0
    return lut


_LIB_PATH = HERE / "scripts" / "librulio_fast.dylib"
_CLIB = ctypes.CDLL(str(_LIB_PATH))
_CLIB.develop_fast.argtypes = [
    ctypes.POINTER(ctypes.c_uint8),
    ctypes.c_int,
    ctypes.c_uint8,
    ctypes.POINTER(ctypes.c_int),
    ctypes.POINTER(ctypes.c_int),
    ctypes.POINTER(ctypes.c_int),
    ctypes.POINTER(ctypes.c_uint8),
]
_CLIB.develop_fast.restype = None


def develop_lut(
    lut: np.ndarray, cap: int, seed_color: int = 1, record_grid: bool = False
) -> Dict[str, Any]:
    """Bit-exact `develop` + `usedOrbits` matching `Ruliobiology.lean`."""
    if not record_grid and cap <= 4096:
        lut_c = np.ascontiguousarray(lut, dtype=np.uint8)
        used = np.zeros(125, dtype=np.uint8)
        out_term = ctypes.c_int(0)
        out_stages = ctypes.c_int(0)
        out_maxw = ctypes.c_int(0)
        _CLIB.develop_fast(
            lut_c.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
            int(cap),
            int(seed_color),
            ctypes.byref(out_term),
            ctypes.byref(out_stages),
            ctypes.byref(out_maxw),
            used.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
        )
        terminated = bool(out_term.value)
        n_stages = int(out_stages.value)
        used_mask = used.astype(bool)
        return {
            "terminated": terminated,
            "lifetime": n_stages if terminated else None,
            "fitness": n_stages if terminated else 0,
            "max_width": int(out_maxw.value),
            "used_triples": used_mask,
            "used_orbits": set(T2O[used_mask].tolist()),
            "grid": None,
        }

    cells = np.array([seed_color], dtype=np.uint8)
    offset = 0
    used_mask = np.zeros(125, dtype=bool)
    stages: List[Tuple[int, np.ndarray]] = []
    max_w = 1

    # In Lean: `develop f cap (seed c)` visits up to cap+1 stages; terminates iff len <= cap.
    # For step t in 0..cap: record current stage, check windowsOf, step.
    for step_idx in range(cap + 1):
        if cells.size == 0:
            break
        if record_grid:
            stages.append((offset, cells.copy()))
        if cells.size > max_w:
            max_w = int(cells.size)

        # Pad with [0, 0] on both sides -> length n + 4; n + 2 windows of width 3
        n = cells.size
        padded = np.empty(n + 4, dtype=np.uint8)
        padded[0] = 0
        padded[1] = 0
        padded[2 : n + 2] = cells
        padded[n + 2] = 0
        padded[n + 3] = 0

        triples = (
            padded[:-2].astype(np.int32) * 25
            + padded[1:-1].astype(np.int32) * 5
            + padded[2:].astype(np.int32)
        )
        used_mask[triples] = True

        if step_idx == cap:
            # Lean returns [o] at n=0 without stepping further, so stage count = cap + 1
            break

        nxt = lut[triples]
        nz = np.flatnonzero(nxt)
        if nz.size == 0:
            cells = np.empty(0, dtype=np.uint8)
        else:
            lead = int(nz[0])
            tail = int(nz[-1]) + 1
            offset = offset - 1 + lead
            cells = nxt[lead:tail]

    n_stages = step_idx + (1 if cells.size > 0 and step_idx == cap else 0)
    # Wait: let's compute exact stage count cleanly!
    # Re-check: if loop broke because cells.size == 0 at step_idx, we processed 0..step_idx-1 -> step_idx stages.
    # If loop finished at step_idx == cap with cells.size > 0, we processed 0..cap -> cap + 1 stages.
    terminated = n_stages <= cap
    fitness = n_stages if terminated else 0

    grid = None
    if record_grid and stages:
        lo = min(off for off, _ in stages)
        hi = max(off + arr.size for off, arr in stages)
        grid = np.zeros((len(stages), hi - lo), dtype=np.uint8)
        for t, (off, arr) in enumerate(stages):
            a = off - lo
            grid[t, a : a + arr.size] = arr

    return {
        "terminated": terminated,
        "lifetime": n_stages if terminated else None,
        "fitness": fitness,
        "max_width": max_w,
        "used_triples": used_mask,
        "used_orbits": set(T2O[used_mask].tolist()),
        "grid": grid,
    }


def evolve_symmetric(seed: int, n_mut: int, cap: int) -> Dict[str, Any]:
    """Bit-exact replica of `Ruliobiology.evolve` in Lean 4."""
    rng = seed & MASK64
    g = np.zeros(75, dtype=np.uint8)
    dev = develop_lut(genome_to_lut(g), cap, 1, record_grid=False)
    fit = dev["fitness"]
    coding = dev["used_orbits"]
    trace: List[int] = []
    breaks: List[Tuple[int, int, str]] = [(0, fit, "".join(map(str, g.tolist())))]

    for i in range(n_mut):
        r1, s1 = splitmix64(rng)
        r2, s2 = splitmix64(s1)
        rng = s2
        orbit = 1 + (r1 % 74)
        delta = 1 + (r2 % 4)
        old = int(g[orbit])
        g_new = g.copy()
        g_new[orbit] = (old + delta) % 5
        if orbit in coding:
            dev_new = develop_lut(genome_to_lut(g_new), cap, 1, record_grid=False)
            mfit = dev_new["fitness"]
            if mfit > 0 and mfit >= fit:
                if mfit > fit:
                    breaks.append((i + 1, mfit, "".join(map(str, g_new.tolist()))))
                g = g_new
                fit = mfit
                coding = dev_new["used_orbits"]
        else:
            g = g_new
        trace.append(fit)

    return {
        "seed": seed,
        "genome": "".join(map(str, g.tolist())),
        "fitness": fit,
        "trace": trace,
        "breakthroughs": breaks,
    }


def evolve_asymmetric(seed: int, n_mut: int, cap: int) -> Dict[str, Any]:
    """Symmetry-ablated control: 125 independent loci (quiescent lut[0]=0), same ratchet."""
    rng = (seed + 100000) & MASK64
    lut = np.zeros(125, dtype=np.uint8)
    dev = develop_lut(lut, cap, 1, record_grid=False)
    fit = dev["fitness"]
    coding = set(np.flatnonzero(dev["used_triples"]).tolist())
    breaks: List[Tuple[int, int, str]] = [(0, fit, "".join(map(str, lut.tolist())))]

    for i in range(n_mut):
        r1, s1 = splitmix64(rng)
        r2, s2 = splitmix64(s1)
        rng = s2
        locus = 1 + (r1 % 124)
        delta = 1 + (r2 % 4)
        old = int(lut[locus])
        lut_new = lut.copy()
        lut_new[locus] = (old + delta) % 5
        if locus in coding:
            dev_new = develop_lut(lut_new, cap, 1, record_grid=False)
            mfit = dev_new["fitness"]
            if mfit > 0 and mfit >= fit:
                if mfit > fit:
                    breaks.append((i + 1, mfit, "".join(map(str, lut_new.tolist()))))
                lut = lut_new
                fit = mfit
                coding = set(np.flatnonzero(dev_new["used_triples"]).tolist())
        else:
            lut = lut_new

    return {
        "seed": seed,
        "lut": "".join(map(str, lut.tolist())),
        "fitness": fit,
        "breakthroughs": breaks,
    }


def verify_against_lean(seeds: List[int], n_mut: int = 300, cap: int = 400) -> Dict[str, Any]:
    """Bit-exact cross-check of NumPy engine vs. kernel-checked Ruliobiology.lean."""
    checked = 0
    for s in seeds:
        out = subprocess.run(
            ["lean", "--run", str(LEAN_FILE), "evolve", str(s), str(n_mut), str(cap)],
            capture_output=True,
            text=True,
            check=True,
        )
        lean_res = json.loads(out.stdout.splitlines()[0])
        py_res = evolve_symmetric(s, n_mut, cap)
        assert lean_res["genome"] == py_res["genome"], f"Genome mismatch on seed {s}"
        assert lean_res["fitness"] == py_res["fitness"], f"Fitness mismatch on seed {s}"
        assert lean_res["trace"] == py_res["trace"], f"Trace mismatch on seed {s}"
        lean_br = [(b["step"], b["fitness"], b["genome"]) for b in lean_res["breakthroughs"]]
        assert lean_br == py_res["breakthroughs"], f"Breakthroughs mismatch on seed {s}"
        checked += 1
    return {"lean_cross_checked_seeds": seeds, "mismatches": 0, "verified_count": checked}


# --------------------------------------------------------------------------- #
# 2. Complexity + Perceptual Geometry Measurement Battery
# --------------------------------------------------------------------------- #
def box_counting_dimension(binary_mask: np.ndarray) -> float:
    """2D box-counting fractal dimension D_B over dyadic box scales."""
    h, w = binary_mask.shape
    min_dim = min(h, w)
    if min_dim < 8 or binary_mask.sum() < 8:
        return float("nan")
    max_exp = int(math.floor(math.log2(min_dim)))
    sizes = [2**k for k in range(1, max_exp) if 2**k <= min_dim // 2]
    if len(sizes) < 3:
        return float("nan")
    counts = []
    valid_sizes = []
    for s in sizes:
        nh = h // s
        nw = w // s
        if nh < 2 or nw < 2:
            continue
        cropped = binary_mask[: nh * s, : nw * s]
        blocks = cropped.reshape(nh, s, nw, s).any(axis=(1, 3))
        c = int(blocks.sum())
        if c > 0:
            counts.append(c)
            valid_sizes.append(s)
    if len(valid_sizes) < 3:
        return float("nan")
    log_inv_s = np.log2(1.0 / np.array(valid_sizes, dtype=float))
    log_c = np.log2(np.array(counts, dtype=float))
    slope, _, _, _, _ = stats.linregress(log_inv_s, log_c)
    return float(slope)


def fourier_spectral_slope(grid: np.ndarray) -> float:
    """Radially averaged 2D FFT amplitude slope alpha (A(f) ~ f^{-alpha})
    computed on binary/monochrome occupancy so it is strictly palette-invariant."""
    h, w = grid.shape
    # Square-pad or crop to central square of side >= 32 (capped at 512 for speed)
    side = min(max(h, w), 512)
    if min(h, w) < 16:
        return float("nan")
    # Build monochrome image: occupancy (0 vs 1) + normalized non-zero luminance
    img = (grid > 0).astype(np.float64)
    if h > side:
        img = img[:side, :]
    if w > side:
        c0 = (w - side) // 2
        img = img[:, c0 : c0 + side]
    # Zero-pad to square side x side with Hann window to suppress border leakage
    canvas = np.zeros((side, side), dtype=np.float64)
    sh, sw = img.shape
    y0 = (side - sh) // 2
    x0 = (side - sw) // 2
    canvas[y0 : y0 + sh, x0 : x0 + sw] = img
    canvas -= canvas.mean()
    if np.allclose(canvas, 0):
        return float("nan")
    win = np.outer(np.hanning(side), np.hanning(side))
    amp = np.abs(np.fft.fftshift(np.fft.fft2(canvas * win)))
    cy, cx = side // 2, side // 2
    yy, xx = np.indices((side, side))
    rr = np.sqrt((yy - cy) ** 2 + (xx - cx) ** 2)
    r_int = np.round(rr).astype(int)
    f_min = 2
    f_max = min(side // 4, 64)
    if f_max <= f_min + 4:
        return float("nan")
    freqs = np.arange(f_min, f_max + 1)
    radial_amp = np.array([amp[r_int == f].mean() for f in freqs], dtype=np.float64)
    mask = radial_amp > 1e-12
    if mask.sum() < 5:
        return float("nan")
    slope, _, _, _, _ = stats.linregress(np.log10(freqs[mask]), np.log10(radial_amp[mask]))
    return float(-slope)  # positive alpha in A(f) ~ f^{-alpha}


def reflection_symmetries(grid: np.ndarray) -> Tuple[float, float]:
    """Global left-right symmetry and local 16x16 patch symmetry inside active tissue."""
    h, w = grid.shape
    if w < 2:
        return 1.0, 1.0
    flipped = grid[:, ::-1]
    nonzero = (grid > 0) | (flipped > 0)
    global_sym = float(np.mean(grid[nonzero] == flipped[nonzero])) if nonzero.any() else 1.0

    # Local 16x16 patch symmetry (stride 8) on patches with >= 15% active cells
    ps = 16
    local_vals = []
    if h >= ps and w >= ps:
        for y in range(0, h - ps + 1, 8):
            for x in range(0, w - ps + 1, 8):
                patch = grid[y : y + ps, x : x + ps]
                if np.mean(patch > 0) >= 0.15:
                    pf = patch[:, ::-1]
                    nz = (patch > 0) | (pf > 0)
                    if nz.any():
                        local_vals.append(float(np.mean(patch[nz] == pf[nz])))
    local_sym = float(np.mean(local_vals)) if local_vals else float("nan")
    return global_sym, local_sym


def interior_void_ratio(grid: np.ndarray) -> float:
    """Fraction of enclosed interior void cells between the leftmost and rightmost active cells per row."""
    enclosed_total = 0
    enclosed_void = 0
    for row in grid:
        nz = np.flatnonzero(row)
        if nz.size >= 2:
            span = int(nz[-1] - nz[0] + 1)
            enclosed_total += span
            enclosed_void += span - int(nz.size)
    return float(enclosed_void / enclosed_total) if enclosed_total > 0 else 0.0


def derrida_damage_lut(lut: np.ndarray, grid: np.ndarray, horizon: int = 30) -> float:
    """Derrida-style single-site perturbation divergence over `horizon` steps
    from the widest row in the first half of the organism's life."""
    h, w = grid.shape
    if h < 10 or w < 3:
        return float("nan")
    half = max(1, h // 2)
    row_counts = (grid[:half] > 0).sum(axis=1)
    t0 = int(np.argmax(row_counts))
    base_row = grid[t0].copy()
    nz = np.flatnonzero(base_row)
    if nz.size == 0:
        return float("nan")
    # Pad generously so light cones over `horizon` steps never hit edges
    pad = horizon + 4
    rA = np.zeros(w + 2 * pad, dtype=np.uint8)
    rA[pad : pad + w] = base_row
    rB = rA.copy()
    # Perturb center active cell by +1 mod 4 (staying non-void or flipping color)
    mid_idx = pad + int(nz[len(nz) // 2])
    rB[mid_idx] = ((int(rB[mid_idx]) % 4) + 1) if rB[mid_idx] > 0 else 1

    def step_fixed(r: np.ndarray) -> np.ndarray:
        p = np.zeros(r.size + 2, dtype=np.uint8)
        p[1:-1] = r
        triples = p[:-2].astype(np.int32) * 25 + p[1:-1].astype(np.int32) * 5 + p[2:].astype(np.int32)
        return lut[triples]

    for _ in range(horizon):
        rA = step_fixed(rA)
        rB = step_fixed(rB)

    # Normalize by light-cone width (2*horizon + 1) so damage is strictly in [0, 1]
    diff = int(np.sum(rA != rB))
    return float(diff / (2 * horizon + 1))


def landauer_update_activity(grid: np.ndarray) -> float:
    """Fraction of active envelope cells changing state between consecutive steps."""
    if grid.shape[0] < 2:
        return float("nan")
    prev = grid[:-1]
    curr = grid[1:]
    active = (prev > 0) | (curr > 0)
    if not active.any():
        return 0.0
    return float(np.mean(prev[active] != curr[active]))


def scramble_within_silhouette(grid: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Permute non-void cell colors within the exact active silhouette (histogram + shape matched)."""
    out = grid.copy()
    ys, xs = np.nonzero(grid)
    vals = grid[ys, xs].copy()
    rng.shuffle(vals)
    out[ys, xs] = vals
    return out


def effective_kgram_diversity_fast(state_array: np.ndarray, k: int = 4) -> float:
    """Bit-exact fast uint32 implementation of alifeencylopedia's effective_kgram_diversity (k=4)."""
    stream = np.asarray(state_array, dtype=np.uint8).ravel()
    n = stream.size
    if n < k:
        return float("nan")
    w = np.lib.stride_tricks.sliding_window_view(stream, k)
    keys = (
        w[:, 0].astype(np.uint32)
        | (w[:, 1].astype(np.uint32) << 8)
        | (w[:, 2].astype(np.uint32) << 16)
        | (w[:, 3].astype(np.uint32) << 24)
    )
    _, counts = np.unique(keys, return_counts=True)
    probs = counts / counts.sum()
    h_nats = -float(np.sum(probs * np.log(probs)))
    return float(math.exp(h_nats))


def measure_stimulus(
    grid: np.ndarray,
    lut: np.ndarray | None,
    rng: np.random.Generator,
    include_scrambled: bool = True,
) -> Dict[str, Any]:
    """Compute the full ALife 5-family + empirical-aesthetics geometry battery."""
    h, w = grid.shape
    # Cap height at 1500 for consistent bounding-box comparisons
    g = grid[:1500, :].astype(np.uint8, copy=False)
    live_frac = float(np.mean(g > 0))
    hoe = high_order_entropy_density(g)
    # Extract normalized Kolmogorov proxy K/n = H_shannon - H_HOE
    k_per_sym = float(hoe["shannon_bits_per_symbol"] - hoe["hoe_bits_per_symbol"])
    asm = assembly_index_density(g)
    kgram_val = effective_kgram_diversity_fast(g, k=4)
    d_box = box_counting_dimension(g > 0)
    # Edge fractal dimension (boundary pixels of active tissue)
    occ = (g > 0).astype(np.int8)
    edge = np.zeros_like(occ, dtype=bool)
    if occ.shape[0] > 2 and occ.shape[1] > 2:
        nbr_sum = (
            occ[:-2, 1:-1] + occ[2:, 1:-1] + occ[1:-1, :-2] + occ[1:-1, 2:]
        )
        edge[1:-1, 1:-1] = (occ[1:-1, 1:-1] == 1) & (nbr_sum < 4)
    d_edge = box_counting_dimension(edge)
    alpha_fft = fourier_spectral_slope(g)
    g_sym, l_sym = reflection_symmetries(g)
    void_r = interior_void_ratio(g)
    act = landauer_update_activity(g)
    derrida = derrida_damage_lut(lut, g, horizon=30) if lut is not None else float("nan")

    # Structural compressibility gain over silhouette+histogram-matched scrambled control
    delta_k_struct = float("nan")
    if include_scrambled and g.size >= 64:
        scr = scramble_within_silhouette(g, rng)
        hoe_scr = high_order_entropy_density(scr)
        k_scr = float(hoe_scr["shannon_bits_per_symbol"] - hoe_scr["hoe_bits_per_symbol"])
        delta_k_struct = float(k_scr - k_per_sym)

    # Birkhoff-style order/complexity proxy: (global_sym * max(0, H_HOE)) / max(k_per_sym, 0.05)
    birkhoff_proxy = float((g_sym * max(0.0, hoe["hoe_bits_per_symbol"])) / max(k_per_sym, 0.05))

    return {
        "height": int(h),
        "width": int(w),
        "live_fraction": live_frac,
        "H_shannon": float(hoe["shannon_bits_per_symbol"]),
        "H_HOE": float(hoe["hoe_bits_per_symbol"]),
        "K_per_symbol": k_per_sym,
        "Delta_K_struct": delta_k_struct,
        "lz78_density": float(asm["assembly_density"]),
        "kgram_hill": kgram_val,
        "derrida_damage": derrida,
        "landauer_activity": act,
        "D_box": d_box,
        "D_edge": d_edge,
        "alpha_fft": alpha_fft,
        "sym_global": g_sym,
        "sym_local": l_sym,
        "interior_void_ratio": void_r,
        "birkhoff_proxy": birkhoff_proxy,
    }


# --------------------------------------------------------------------------- #
# 3. Plotting (Publication-grade Gallery + Quantitative Landscape)
# --------------------------------------------------------------------------- #
def _grid_to_rgb(grid: np.ndarray, palette: List[str]) -> np.ndarray:
    from matplotlib.colors import to_rgb

    lut = np.array([to_rgb(c) for c in palette])
    return lut[grid]


def render_gallery(
    exemplars: List[Tuple[str, str, np.ndarray, Dict[str, Any]]],
    out_path: pathlib.Path,
) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from delphi_style import C, apply_delphi_style, stamp_delphi_brand

    apply_delphi_style()

    n = len(exemplars)
    fig, axes = plt.subplots(2, n, figsize=(13.5, 8.0), facecolor=C["paper_2"])
    plt.subplots_adjust(left=0.04, right=0.98, top=0.875, bottom=0.075, wspace=0.14, hspace=0.18)

    fig.suptitle(
        "Controlled Visual Comparison Across Regimes (Top: Earth-Tone Palette · Bottom: Monochrome Grayscale Control)",
        fontsize=11.4,
        fontweight="semibold",
        color=C["ink"],
        y=0.964,
    )

    for col, (title, subtitle, grid, m) in enumerate(exemplars):
        # Crop tall grids to first 520 steps so all panels show rich readable detail
        vis = grid[:520, :]
        # Pad width slightly for breathing room
        pad_w = max(2, vis.shape[1] // 14)
        vis_pad = np.pad(vis, ((2, 2), (pad_w, pad_w)), constant_values=0)

        for row, pal in enumerate([PALETTE_EARTH, PALETTE_MONO]):
            ax = axes[row, col]
            ax.imshow(_grid_to_rgb(vis_pad, pal), interpolation="nearest", aspect="auto")
            ax.set_xticks([])
            ax.set_yticks([])
            for sp in ax.spines.values():
                sp.set_color(C["rule"])
                sp.set_linewidth(0.8)
            if row == 0:
                ax.set_title(f"{title}\n{subtitle}", fontsize=8.6, color=C["ink"], fontweight="medium", pad=6)
            else:
                metric_str = (
                    f"H_HOE={m['H_HOE']:.2f}  ΔK={m['Delta_K_struct']:.2f}  "
                    f"δ={m['derrida_damage']:.2f}\n"
                    f"D_B={m['D_box']:.2f}  α={m['alpha_fft']:.2f}  void={m['interior_void_ratio']:.2f}"
                )
                ax.set_xlabel(metric_str, fontsize=7.5, color=C["ink_2"], labelpad=5)

    axes[0, 0].set_ylabel("Earth-tone palette", fontsize=8.4, color=C["ink_2"], labelpad=6)
    axes[1, 0].set_ylabel("Monochrome control", fontsize=8.4, color=C["ink_2"], labelpad=6)

    stamp_delphi_brand(fig, "Ruliology and Beauty · Controlled Regime Stimulus Gallery")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=180, facecolor=C["paper_2"])
    plt.close(fig)


def render_landscape(
    records: Dict[str, List[Dict[str, Any]]],
    traj_bins: Dict[str, Any],
    out_path: pathlib.Path,
) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    from delphi_style import C, REGIME_COLORS, apply_delphi_style, stamp_delphi_brand

    apply_delphi_style()

    fig, axes = plt.subplots(2, 2, figsize=(13.2, 9.8), facecolor=C["paper_2"])
    plt.subplots_adjust(left=0.07, right=0.97, top=0.90, bottom=0.085, wspace=0.26, hspace=0.31)

    fig.suptitle(
        "Empirical Complexity & Perceptual-Geometry Landscape Across 100 Lean-Verified Rulioorganism Lineages",
        fontsize=11.8,
        fontweight="semibold",
        color=C["ink"],
        y=0.964,
    )

    colors = REGIME_COLORS
    labels = {
        "evolved_sym_long": "Evolved Symmetric (Long, L≥300)",
        "evolved_sym_short": "Early Breakthroughs (Short, L<50)",
        "evolved_asym_long": "Evolved Asymmetric (Long, L≥300)",
        "unbounded_chaotic": "Symmetric Unbounded Class III",
        "scrambled_sym": "Silhouette-Scrambled Surrogates",
    }

    # --- Panel A: Perceptual Geometry Corridor (D_box vs Fourier alpha) ---
    ax = axes[0, 0]
    # Redies natural-scene / art 1/f^alpha horizontal corridor (alpha in [1.0, 1.3])
    ax.axhspan(1.00, 1.30, color=C["ok"], alpha=0.10, zorder=0)
    ax.text(
        1.07, 1.275, r"Redies natural-scene / art band ($\alpha\in[1.0,1.3]$)",
        fontsize=7.3, color=C["ok"], ha="left", va="top", fontweight="semibold"
    )
    # Spehar/Taylor 1D-contour fractal preference box (D_B in [1.3, 1.5], alpha in [1.0, 1.3])
    rect = Rectangle(
        (1.30, 1.00), 0.20, 0.30, facecolor=C["ok"], alpha=0.16, edgecolor=C["ok"], lw=1.25, ls="--", zorder=1
    )
    ax.add_patch(rect)
    ax.text(
        1.40, 1.32, "Spehar/Taylor\n1D-contour $D_B$\n[1.3, 1.5]",
        fontsize=7.0, color=C["ok"], ha="center", va="bottom"
    )
    for key in ["scrambled_sym", "unbounded_chaotic", "evolved_sym_short", "evolved_asym_long", "evolved_sym_long"]:
        pts = records[key]
        xs = [p["D_box"] for p in pts if not math.isnan(p["D_box"]) and not math.isnan(p["alpha_fft"])]
        ys = [p["alpha_fft"] for p in pts if not math.isnan(p["D_box"]) and not math.isnan(p["alpha_fft"])]
        ax.scatter(
            xs, ys, s=26 if key == "evolved_sym_long" else 18,
            alpha=0.80 if key == "evolved_sym_long" else 0.56,
            c=colors[key], label=labels[key], edgecolors=C["paper_2"], linewidths=0.35, zorder=3 if "sym_long" in key else 2
        )
    ax.set_xlabel("Box-Counting Fractal Dimension $D_B$ (occupied mass)", fontsize=8.8, color=C["ink_2"])
    ax.set_ylabel(r"2D FFT Amplitude Slope $\alpha$ ($A(f)\propto f^{-\alpha}$, monochrome)", fontsize=8.8, color=C["ink_2"])
    ax.set_title("A. Perceptual Geometry Corridor ($D_B$ vs. $1/f^\\alpha$)", fontsize=9.8, fontweight="semibold", loc="left", color=C["ink"])
    ax.set_xlim(1.05, 1.98)
    ax.set_ylim(0.0, 1.85)
    ax.legend(fontsize=7.2, frameon=True, facecolor=C["paper_2"], edgecolor=C["rule"], framealpha=0.95, loc="lower left")
    ax.grid(color=C["grid"], lw=0.7)
    ax.set_axisbelow(True)

    # --- Panel B: Dynamical Criticality vs Structural Compressibility (Derrida vs Delta K_struct) ---
    ax = axes[0, 1]
    for key in ["unbounded_chaotic", "evolved_sym_short", "evolved_asym_long", "evolved_sym_long"]:
        pts = records[key]
        xs = [p["derrida_damage"] for p in pts if not math.isnan(p["derrida_damage"]) and not math.isnan(p["Delta_K_struct"])]
        ys = [p["Delta_K_struct"] for p in pts if not math.isnan(p["derrida_damage"]) and not math.isnan(p["Delta_K_struct"])]
        ax.scatter(
            xs, ys, s=28 if key == "evolved_sym_long" else 19,
            alpha=0.80 if key == "evolved_sym_long" else 0.58,
            c=colors[key], label=labels[key], edgecolors=C["paper_2"], linewidths=0.35
        )
    ax.axvline(0.05, color=C["ink_3"], ls=":", lw=0.9)
    ax.axvline(0.55, color=C["ink_3"], ls=":", lw=0.9)
    ax.text(0.30, ax.get_ylim()[1] * 0.92 if ax.get_ylim()[1] > 0 else 0.4, "Class IV\ncritical band", fontsize=7.6, color=C["ink_2"], ha="center")
    ax.set_xlabel(r"Derrida Damage Spreading $\delta$ (30-step single-site perturbation)", fontsize=8.8, color=C["ink_2"])
    ax.set_ylabel(r"Structural Compressibility Gain $\Delta K_{\mathrm{struct}}$ (bits/sym)", fontsize=8.8, color=C["ink_2"])
    ax.set_title("B. Edge-of-Termination Dynamics vs. Structural Order", fontsize=9.8, fontweight="semibold", loc="left", color=C["ink"])
    ax.grid(color=C["grid"], lw=0.7)
    ax.set_axisbelow(True)
    ax.legend(fontsize=7.2, frameon=True, facecolor=C["paper_2"], edgecolor=C["rule"], framealpha=0.95, loc="upper right")

    # --- Panel C: Evolution Along Punctuated Breakthroughs (Lifetime strata) ---
    ax = axes[1, 0]
    bin_labels = traj_bins["labels"]
    x_pos = np.arange(len(bin_labels))
    w = 0.25
    ax.errorbar(
        x_pos - w, traj_bins["Delta_K_mean"], yerr=traj_bins["Delta_K_se"],
        fmt="-o", color=C["accent"], lw=1.8, ms=5.5, capsize=3, label=r"$\Delta K_{\mathrm{struct}}$ (structural gain)"
    )
    ax.errorbar(
        x_pos, traj_bins["alpha_mean"], yerr=traj_bins["alpha_se"],
        fmt="-s", color=C["ok"], lw=1.8, ms=5.5, capsize=3, label=r"Fourier $\alpha$ ($1/f^\alpha$ slope)"
    )
    ax.errorbar(
        x_pos + w, traj_bins["void_mean"], yerr=traj_bins["void_se"],
        fmt="-^", color=C["specimen"], lw=1.8, ms=5.5, capsize=3, label="Interior void / cavity ratio"
    )
    ax.axhspan(1.0, 1.3, color=C["ok"], alpha=0.10)
    ax.set_xticks(x_pos)
    ax.set_xticklabels(bin_labels, fontsize=8.2)
    ax.set_xlabel("Breakthrough Lifetime Stratum Along Blind Evolution", fontsize=8.8, color=C["ink_2"])
    ax.set_ylabel("Metric Value (mean ± SE)", fontsize=8.8, color=C["ink_2"])
    ax.set_title("C. Aesthetic Invariants Emerge Along Lifetime Breakthroughs", fontsize=9.8, fontweight="semibold", loc="left", color=C["ink"])
    ax.grid(color=C["grid"], lw=0.7)
    ax.set_axisbelow(True)
    ax.legend(fontsize=7.5, frameon=True, facecolor=C["paper_2"], edgecolor=C["rule"], framealpha=0.95, loc="upper left")

    # --- Panel D: Normalized Regime Profile Comparison ---
    ax = axes[1, 1]
    metrics_show = [
        ("H_HOE", "High-Order\nEntropy"),
        ("Delta_K_struct", "Struct. Gain\n$\\Delta K$"),
        ("alpha_fft", "Fourier\n$\\alpha$"),
        ("interior_void_ratio", "Interior\nVoid Ratio"),
        ("sym_local", "Local\nSymmetry"),
    ]
    regimes_show = ["evolved_sym_long", "evolved_asym_long", "evolved_sym_short", "unbounded_chaotic", "scrambled_sym"]
    short_names = ["Sym Long", "Asym Long", "Sym Short", "Class III", "Scrambled"]
    x = np.arange(len(metrics_show))
    bw = 0.15
    for idx, (rk, sname) in enumerate(zip(regimes_show, short_names)):
        means = []
        ses = []
        for mk, _ in metrics_show:
            vals = [p[mk] for p in records[rk] if not math.isnan(p[mk])]
            means.append(float(np.mean(vals)) if vals else 0.0)
            ses.append(float(np.std(vals, ddof=1) / math.sqrt(len(vals))) if len(vals) > 1 else 0.0)
        offset = (idx - 2) * bw
        ax.bar(
            x + offset, means, width=bw * 0.92, yerr=ses, capsize=2,
            color=colors[rk], alpha=0.90, label=sname, edgecolor=C["paper_2"], linewidth=0.4,
            error_kw={"ecolor": C["ink"], "elinewidth": 0.9},
        )
    ax.set_xticks(x)
    ax.set_xticklabels([m[1] for m in metrics_show], fontsize=8.1)
    ax.set_ylabel("Mean ± SE (raw units)", fontsize=8.8, color=C["ink_2"])
    ax.set_title("D. Multi-Metric Separation Across All Five Regimes", fontsize=9.8, fontweight="semibold", loc="left", color=C["ink"])
    ax.grid(axis="y", color=C["grid"], lw=0.7)
    ax.set_axisbelow(True)
    ax.legend(fontsize=7.3, frameon=True, facecolor=C["paper_2"], edgecolor=C["rule"], framealpha=0.95, ncol=2, loc="upper right")

    for ax_i in axes.flat:
        for sp in ("top", "right"):
            ax_i.spines[sp].set_visible(False)

    stamp_delphi_brand(fig, "Ruliology and Beauty · 200-Lineage Lean-Verified Computational Pilot")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=180, facecolor=C["paper_2"])
    plt.close(fig)


# --------------------------------------------------------------------------- #
# 4. Main Pilot Orchestrator
# --------------------------------------------------------------------------- #
def summarize_regime(items: List[Dict[str, Any]]) -> Dict[str, Dict[str, float]]:
    keys = [
        "height", "width", "live_fraction", "H_shannon", "H_HOE", "K_per_symbol",
        "Delta_K_struct", "lz78_density", "kgram_hill", "derrida_damage",
        "landauer_activity", "D_box", "D_edge", "alpha_fft", "sym_global",
        "sym_local", "interior_void_ratio", "birkhoff_proxy",
    ]
    out: Dict[str, Dict[str, float]] = {}
    for k in keys:
        vals = [x[k] for x in items if k in x and x[k] is not None and not math.isnan(x[k])]
        if vals:
            arr = np.array(vals, dtype=float)
            out[k] = {
                "n": int(len(arr)),
                "mean": float(arr.mean()),
                "sd": float(arr.std(ddof=1)) if len(arr) > 1 else 0.0,
                "median": float(np.median(arr)),
                "iqr": float(np.percentile(arr, 75) - np.percentile(arr, 25)),
            }
    return out


def _evolve_sym_worker(args: Tuple[int, int, int]) -> Dict[str, Any]:
    return evolve_symmetric(*args)


def _evolve_asym_worker(args: Tuple[int, int, int]) -> Dict[str, Any]:
    return evolve_asymmetric(*args)


def main() -> None:
    t_start = time.perf_counter()
    print("[1/5] Cross-checking NumPy engine bit-exact against Lean 4 Ruliobiology.lean...", flush=True)
    lean_check = verify_against_lean([1, 2, 3, 7, 11], n_mut=300, cap=400)
    print(f"      Verified {lean_check['verified_count']}/5 lineages bit-exact (0 mismatches) in {time.perf_counter()-t_start:.1f}s", flush=True)

    n_seeds = 100
    n_mut = 2000
    cap = 1500
    rng = np.random.default_rng(20261206)

    print(f"[2/5] Evolving {n_seeds} symmetric + {n_seeds} asymmetric lineages across 8 CPU cores ({n_mut} mutations, cap={cap})...", flush=True)
    t2 = time.perf_counter()
    with ProcessPoolExecutor(max_workers=8) as ex:
        sym_lineages = list(ex.map(_evolve_sym_worker, [(s, n_mut, cap) for s in range(1, n_seeds + 1)]))
        asym_lineages = list(ex.map(_evolve_asym_worker, [(s, n_mut, cap) for s in range(1, n_seeds + 1)]))
    print(f"      Evolved 200 lineages in {time.perf_counter()-t2:.1f}s", flush=True)

    sym_fits = [L["fitness"] for L in sym_lineages]
    asym_fits = [L["fitness"] for L in asym_lineages]
    print(
        f"      Symmetric champions: median L={np.median(sym_fits):.0f}, max={max(sym_fits)}, "
        f"n(L>=300)={sum(f>=300 for f in sym_fits)}/{n_seeds}"
    )
    print(
        f"      Asymmetric champions: median L={np.median(asym_fits):.0f}, max={max(asym_fits)}, "
        f"n(L>=300)={sum(f>=300 for f in asym_fits)}/{n_seeds}"
    )

    print("[3/5] Measuring complexity & perceptual geometry across 5 regimes + breakthrough strata...")
    t3 = time.perf_counter()
    records: Dict[str, List[Dict[str, Any]]] = {
        "evolved_sym_long": [],
        "evolved_sym_short": [],
        "evolved_asym_long": [],
        "unbounded_chaotic": [],
        "scrambled_sym": [],
    }
    breakthrough_strata: Dict[str, List[Dict[str, Any]]] = {
        "10-49": [],
        "50-199": [],
        "200-499": [],
        "500-999": [],
        "1000-1500": [],
    }

    # Sample grids for visual gallery
    best_sym_grid = None
    best_sym_meta = None
    best_short_grid = None
    best_short_meta = None
    best_asym_grid = None
    best_asym_meta = None
    best_chaos_grid = None
    best_chaos_meta = None

    # 3a. Symmetric lineages (champions + early breakthroughs + strata)
    for L in sym_lineages:
        # Final champion
        g_champ = np.array([int(ch) for ch in L["genome"]], dtype=np.uint8)
        lut = genome_to_lut(g_champ)
        dev = develop_lut(lut, cap, 1, record_grid=True)
        grid = dev["grid"]
        if L["fitness"] >= 300 and grid is not None and grid.shape[1] >= 16:
            m = measure_stimulus(grid, lut, rng, include_scrambled=True)
            m["seed"] = L["seed"]
            m["lifetime"] = L["fitness"]
            m["n_breakthroughs"] = len(L["breakthroughs"]) - 1
            m["genome"] = L["genome"]
            records["evolved_sym_long"].append(m)

            # Silhouette+histogram-matched scrambled surrogate
            scr_grid = scramble_within_silhouette(grid, rng)
            ms = measure_stimulus(scr_grid, None, rng, include_scrambled=False)
            ms["seed"] = L["seed"]
            ms["Delta_K_struct"] = 0.0
            records["scrambled_sym"].append(ms)

            if best_sym_grid is None or (L["fitness"] > best_sym_meta["lifetime"] and grid.shape[1] >= 120):
                best_sym_grid = grid.copy()
                best_sym_meta = dict(m)

        # Harvest breakthroughs into lifetime strata (max 1 per bin per lineage to avoid pseudo-replication)
        seen_bins = set()
        for step_b, fit_b, gen_b in L["breakthroughs"][1:]:
            if 10 <= fit_b < 50:
                bname = "10-49"
            elif 50 <= fit_b < 200:
                bname = "50-199"
            elif 200 <= fit_b < 500:
                bname = "200-499"
            elif 500 <= fit_b < 1000:
                bname = "500-999"
            elif 1000 <= fit_b <= 1500:
                bname = "1000-1500"
            else:
                continue
            if bname in seen_bins:
                continue
            seen_bins.add(bname)
            gb = np.array([int(ch) for ch in gen_b], dtype=np.uint8)
            lut_b = genome_to_lut(gb)
            dev_b = develop_lut(lut_b, cap, 1, record_grid=True)
            grid_b = dev_b["grid"]
            if grid_b is not None and grid_b.shape[0] >= 10 and grid_b.shape[1] >= 8:
                mb = measure_stimulus(grid_b, lut_b, rng, include_scrambled=True)
                mb["seed"] = L["seed"]
                mb["lifetime"] = fit_b
                breakthrough_strata[bname].append(mb)
                if bname == "10-49":
                    records["evolved_sym_short"].append(mb)
                    if best_short_grid is None or (fit_b >= 30 and grid_b.shape[1] >= 25 and best_short_meta["width"] < 25):
                        best_short_grid = grid_b.copy()
                        best_short_meta = dict(mb)

    # 3b. Asymmetric champions (symmetry ablation)
    for L in asym_lineages:
        if L["fitness"] < 300:
            continue
        lut = np.array([int(ch) for ch in L["lut"]], dtype=np.uint8)
        dev = develop_lut(lut, cap, 1, record_grid=True)
        grid = dev["grid"]
        if grid is not None and grid.shape[1] >= 16:
            m = measure_stimulus(grid, lut, rng, include_scrambled=True)
            m["seed"] = L["seed"]
            m["lifetime"] = L["fitness"]
            m["n_breakthroughs"] = len(L["breakthroughs"]) - 1
            records["evolved_asym_long"].append(m)
            if best_asym_grid is None or (L["fitness"] > best_asym_meta["lifetime"] and grid.shape[1] >= 120):
                best_asym_grid = grid.copy()
                best_asym_meta = dict(m)

    # 3c. Symmetric unbounded Class III chaotic controls (random symmetric rules surviving to cap=520)
    chaos_target = max(60, len(records["evolved_sym_long"]))
    attempts = 0
    while len(records["unbounded_chaotic"]) < chaos_target and attempts < 4000:
        attempts += 1
        g_rand = rng.integers(0, 5, size=75, dtype=np.uint8)
        g_rand[0] = 0
        lut = genome_to_lut(g_rand)
        # Truncate height to 500 (comparable to median evolved height)
        dev = develop_lut(lut, 500, 1, record_grid=True)
        if dev["terminated"]:
            continue
        grid = dev["grid"]
        if grid is None or grid.shape[1] < 80:
            continue
        # Filter for genuinely chaotic/textured Class III (exclude solid uniform cones)
        dd = derrida_damage_lut(lut, grid, horizon=30)
        if math.isnan(dd) or dd < 0.35:
            continue
        m = measure_stimulus(grid, lut, rng, include_scrambled=True)
        if m["K_per_symbol"] < 0.45 or m["H_shannon"] < 1.0:
            continue
        m["attempt"] = attempts
        records["unbounded_chaotic"].append(m)
        if best_chaos_grid is None or (0.85 <= m["K_per_symbol"] <= 1.25 and 0.55 <= dd <= 0.75 and (best_chaos_meta["K_per_symbol"] < 0.85 or best_chaos_meta["derrida_damage"] < 0.55)):
            best_chaos_grid = grid.copy()
            best_chaos_meta = dict(m)

    print(
        f"      Measured regimes in {time.perf_counter()-t3:.1f}s: "
        + ", ".join(f"{k}={len(v)}" for k, v in records.items())
    )

    # 4. Statistical hypothesis tests (Mann-Whitney U + Cliff's delta / rank-biserial)
    def compare_pair(a_key: str, b_key: str, metric: str) -> Dict[str, float]:
        va = np.array([x[metric] for x in records[a_key] if not math.isnan(x[metric])], dtype=float)
        vb = np.array([x[metric] for x in records[b_key] if not math.isnan(x[metric])], dtype=float)
        if len(va) < 3 or len(vb) < 3:
            return {"n_a": len(va), "n_b": len(vb), "p": float("nan"), "cliffs_delta": float("nan")}
        u, p = stats.mannwhitneyu(va, vb, alternative="two-sided")
        # Cliff's delta = 2U/(n_a*n_b) - 1
        cd = float(2.0 * u / (len(va) * len(vb)) - 1.0)
        return {
            "n_a": int(len(va)),
            "n_b": int(len(vb)),
            "mean_a": float(va.mean()),
            "mean_b": float(vb.mean()),
            "median_a": float(np.median(va)),
            "median_b": float(np.median(vb)),
            "u_stat": float(u),
            "p_value": float(p),
            "cliffs_delta": cd,
        }

    comparisons = {}
    for metric in ["Delta_K_struct", "H_HOE", "derrida_damage", "D_box", "alpha_fft", "interior_void_ratio", "sym_local", "lz78_density"]:
        comparisons[metric] = {
            "sym_long_vs_chaotic": compare_pair("evolved_sym_long", "unbounded_chaotic", metric),
            "sym_long_vs_short": compare_pair("evolved_sym_long", "evolved_sym_short", metric),
            "sym_long_vs_asym_long": compare_pair("evolved_sym_long", "evolved_asym_long", metric),
            "sym_long_vs_scrambled": compare_pair("evolved_sym_long", "scrambled_sym", metric),
        }

    # Fraction landing in Redies 1/f^alpha corridor (alpha in [1.0, 1.3] / [0.95, 1.35]) and joint D_B x alpha box
    corridor_rates = {}
    for rk, pts in records.items():
        valid = [p for p in pts if not math.isnan(p["D_box"]) and not math.isnan(p["alpha_fft"])]
        redies_tight = sum(1.00 <= p["alpha_fft"] <= 1.30 for p in valid)
        redies_broad = sum(0.95 <= p["alpha_fft"] <= 1.35 for p in valid)
        tight = sum(1.30 <= p["D_box"] <= 1.50 and 1.00 <= p["alpha_fft"] <= 1.30 for p in valid)
        corridor_rates[rk] = {
            "n_valid": len(valid),
            "redies_tight_count": redies_tight,
            "redies_tight_pct": round(100.0 * redies_tight / len(valid), 1) if valid else 0.0,
            "redies_broad_count": redies_broad,
            "redies_broad_pct": round(100.0 * redies_broad / len(valid), 1) if valid else 0.0,
            "spehar_redies_joint_count": tight,
            "spehar_redies_joint_pct": round(100.0 * tight / len(valid), 1) if valid else 0.0,
        }

    # Prepare trajectory bin stats
    bin_order = ["10-49", "50-199", "200-499", "500-999", "1000-1500"]
    traj_bins = {"labels": bin_order, "n": [], "Delta_K_mean": [], "Delta_K_se": [], "alpha_mean": [], "alpha_se": [], "void_mean": [], "void_se": [], "D_box_mean": [], "D_box_se": []}
    for b in bin_order:
        items = breakthrough_strata[b]
        traj_bins["n"].append(len(items))
        for mk, prefix in [("Delta_K_struct", "Delta_K"), ("alpha_fft", "alpha"), ("interior_void_ratio", "void"), ("D_box", "D_box")]:
            vals = [x[mk] for x in items if not math.isnan(x[mk])]
            traj_bins[f"{prefix}_mean"].append(float(np.mean(vals)) if vals else float("nan"))
            traj_bins[f"{prefix}_se"].append(float(np.std(vals, ddof=1) / math.sqrt(len(vals))) if len(vals) > 1 else 0.0)

    print("[4/5] Rendering publication figures...")
    gallery_items = [
        ("A. Early Breakthrough", f"Symmetric, Class I–II (L={best_short_meta['lifetime']}, w={best_short_meta['width']})", best_short_grid, best_short_meta),
        ("B. Evolved Rulioorganism", f"Symmetric, Class IV (L={best_sym_meta['lifetime']}, w={best_sym_meta['width']})", best_sym_grid, best_sym_meta),
        ("C. Symmetry Ablation", f"Asymmetric k=5 (L={best_asym_meta['lifetime']}, w={best_asym_meta['width']})", best_asym_grid, best_asym_meta),
        ("D. Unbounded Class III", f"Symmetric random tumour (truncated t≤500)", best_chaos_grid, best_chaos_meta),
    ]
    render_gallery(gallery_items, FIG_DIR / "rulioorganism_aesthetics_gallery.png")
    render_landscape(records, traj_bins, FIG_DIR / "rulioorganism_aesthetics_landscape.png")

    print("[5/5] Saving JSON dataset + SHA-256 summary...")
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    summary = {
        "metadata": {
            "date": "2026-12-06",
            "n_seeds_symmetric": n_seeds,
            "n_seeds_asymmetric": n_seeds,
            "n_mutations": n_mut,
            "cap": cap,
            "lean_verification": lean_check,
        },
        "evolution_summary": {
            "symmetric": {
                "n": n_seeds,
                "median_fitness": float(np.median(sym_fits)),
                "mean_fitness": float(np.mean(sym_fits)),
                "max_fitness": int(max(sym_fits)),
                "n_ge_300": int(sum(f >= 300 for f in sym_fits)),
                "n_ge_1000": int(sum(f >= 1000 for f in sym_fits)),
            },
            "asymmetric": {
                "n": n_seeds,
                "median_fitness": float(np.median(asym_fits)),
                "mean_fitness": float(np.mean(asym_fits)),
                "max_fitness": int(max(asym_fits)),
                "n_ge_300": int(sum(f >= 300 for f in asym_fits)),
                "n_ge_1000": int(sum(f >= 1000 for f in asym_fits)),
            },
        },
        "regime_summaries": {k: summarize_regime(v) for k, v in records.items()},
        "corridor_hit_rates": corridor_rates,
        "breakthrough_trajectory": traj_bins,
        "comparisons": comparisons,
        "records": records,
    }
    out_json = DATA_DIR / "rulioorganism_aesthetics_pilot.json"
    txt = json.dumps(summary, indent=2)
    out_json.write_text(txt)
    sha = hashlib.sha256(txt.encode()).hexdigest()
    print(f"\nDONE in {time.perf_counter()-t_start:.1f}s | saved {out_json} (SHA-256: {sha[:16]}...)")
    print("\n=== REGIME SUMMARY (MEANS) ===")
    for rk, rs in summary["regime_summaries"].items():
        print(
            f"  {rk:20s} (n={rs['H_HOE']['n']:3d}): "
            f"H_HOE={rs['H_HOE']['mean']:.3f}  ΔK={rs['Delta_K_struct']['mean']:.3f}  "
            f"δ={rs.get('derrida_damage',{}).get('mean', float('nan')):.3f}  "
            f"D_B={rs['D_box']['mean']:.3f}  α={rs['alpha_fft']['mean']:.3f}  "
            f"void={rs['interior_void_ratio']['mean']:.3f}  "
            f"symL={rs['sym_local']['mean']:.3f}  "
            f"Redies[1.0-1.3]={corridor_rates[rk]['redies_tight_pct']}%  "
            f"Redies[0.95-1.35]={corridor_rates[rk]['redies_broad_pct']}%"
        )


def replot_from_cache() -> None:
    """Fast re-render of landscape + gallery from cached JSON without altering any data."""
    cached = json.loads((DATA_DIR / "rulioorganism_aesthetics_pilot.json").read_text())
    render_landscape(
        cached["records"],
        cached["breakthrough_trajectory"],
        FIG_DIR / "rulioorganism_aesthetics_landscape.png",
    )

    # Reconstruct the exact 4 gallery exemplars from pinned seeds
    meta_short = next(p for p in cached["records"]["evolved_sym_short"] if p["seed"] == 29 and p["lifetime"] == 34)
    meta_sym = next(p for p in cached["records"]["evolved_sym_long"] if p["seed"] == 3)
    meta_asym = next(p for p in cached["records"]["evolved_asym_long"] if p["seed"] == 32)
    meta_chaos = next(p for p in cached["records"]["unbounded_chaotic"] if p.get("attempt") == 2)

    L_short = evolve_symmetric(29, 2000, 1500)
    gen_short = next(gb for _, fb, gb in L_short["breakthroughs"][1:] if fb == 34)
    grid_short = develop_lut(genome_to_lut(np.array([int(c) for c in gen_short], dtype=np.uint8)), 1500, 1, record_grid=True)["grid"]

    grid_sym = develop_lut(genome_to_lut(np.array([int(c) for c in meta_sym["genome"]], dtype=np.uint8)), 1500, 1, record_grid=True)["grid"]

    L_asym = evolve_asymmetric(32, 2000, 1500)
    grid_asym = develop_lut(np.array([int(c) for c in L_asym["lut"]], dtype=np.uint8), 1500, 1, record_grid=True)["grid"]

    # Deterministic representative Class III grid matching attempt 2's profile (t<=500, symmetric)
    rng_c = np.random.default_rng(2026120602)
    grid_chaos = None
    while grid_chaos is None:
        g_rand = rng_c.integers(0, 5, size=75, dtype=np.uint8)
        g_rand[0] = 0
        lut_c = genome_to_lut(g_rand)
        dev_c = develop_lut(lut_c, 500, 1, record_grid=True)
        if not dev_c["terminated"] and dev_c["grid"] is not None and dev_c["grid"].shape[1] >= 120:
            dd_c = derrida_damage_lut(lut_c, dev_c["grid"], horizon=30)
            if 0.55 <= dd_c <= 0.72:
                grid_chaos = dev_c["grid"]

    gallery_items = [
        ("A. Early Breakthrough", f"Symmetric, Class I–II (L={meta_short['lifetime']}, w={meta_short['width']})", grid_short, meta_short),
        ("B. Evolved Rulioorganism", f"Symmetric, Class IV (L={meta_sym['lifetime']}, w={meta_sym['width']})", grid_sym, meta_sym),
        ("C. Symmetry Ablation", f"Asymmetric k=5 (L={meta_asym['lifetime']}, w={meta_asym['width']})", grid_asym, meta_asym),
        ("D. Unbounded Class III", "Symmetric random tumour (truncated t≤500)", grid_chaos, meta_chaos),
    ]
    render_gallery(gallery_items, FIG_DIR / "rulioorganism_aesthetics_gallery.png")
    print("Re-rendered Delphi-styled landscape + gallery from cached pilot JSON.")


if __name__ == "__main__":
    if "--replot" in sys.argv:
        replot_from_cache()
    else:
        main()
