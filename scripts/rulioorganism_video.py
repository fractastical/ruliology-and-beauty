#!/usr/bin/env python3
# /// script
# requires-python = ">=3.13"
# dependencies = ["numpy==2.5.5", "scipy==1.18.1", "pillow==13.0.0", "matplotlib", "pandas", "statsmodels", "scikit-learn"]
# ///
"""~70-second narrated summary video of the rulioorganism aesthetics paper (dark, cinematic version).

Every organism on screen is real: grown by our engines, taken from the five-engine comparison in
ports/engines_side_by_side.npz (run ports/engines_side_by_side.py first), the Rust port's lineage, or
the plates raters actually saw (studies/*/stimuli/plates). Numbers come from the studies' results files.
Narration: macOS `say`. Background music: a quiet ambient chord synthesised here (no third-party audio).
Output: videos/rulioorganism_summary.mp4 (1920x1080, 30 fps, H.264/AAC).
Usage: uv run scripts/rulioorganism_video.py [contact-sheet.png] [--voice-dir DIR]
With --voice-dir, scene N's narration is read from DIR/scene_NN.{wav,m4a,aiff,mp3} when that file exists
(recorded by a person; see videos/NARRATION.md), otherwise synthesised with `say`. Each scene lasts at
least as long as its narration.
"""
import json, subprocess, sys, tempfile, wave
from pathlib import Path
import numpy as np
from PIL import ImageOps, Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import rulioorganism_reanalysis as R  # noqa: E402

OUT = ROOT / "videos/rulioorganism_summary.mp4"
_args = sys.argv[1:]
VOICE_DIR = Path(_args[_args.index("--voice-dir") + 1]) if "--voice-dir" in _args else None
_pos = [a for i, a in enumerate(_args) if a != "--voice-dir" and (i == 0 or _args[i - 1] != "--voice-dir")]
SHEET = Path(_pos[0]) if _pos else Path(tempfile.gettempdir()) / "rulio_video_frames.png"
W, H, FPS = 1920, 1080, 30
BG = np.array([10, 11, 15], np.uint8)
TXT, MUTED, ACCENT, TEAL = (236, 233, 226), (128, 130, 140), (249, 202, 6), (15, 206, 172)
PALETTE = np.array([BG, [15, 206, 172], [139, 98, 255], [249, 202, 6], [255, 105, 40]], np.uint8)
VOICE, RATE = "Samantha", 175
AV = "/System/Library/Fonts/Avenir Next.ttc"
WEIGHT = {"ultra": 10, "regular": 7, "medium": 5, "demi": 2}
_F = {}
def font(size, w="regular"):
    if w == "ultra" and size < 90: w = "regular"          # hairlines vanish under video compression
    return _F.setdefault((size, w), ImageFont.truetype(AV, size, index=WEIGHT[w]))

R.compile_engine()
def grid(genome, cap=1500):
    g, _ = R.grid_of(np.asarray(R.T2O_lut([int(c) for c in genome] if isinstance(genome, str) else genome), np.uint8), cap)
    return g

# ---------- images: organism -> RGB on the dark background, plus a soft glow ----------
def glowed(rgb):
    """Return an RGB array with a soft additive glow (screen-blended blur of the coloured cells)."""
    lit = (rgb.astype(np.int16) - BG.astype(np.int16)).clip(0, 255).astype(np.uint8)   # glow only from coloured cells
    blur = np.asarray(Image.fromarray(lit).filter(ImageFilter.GaussianBlur(max(3, rgb.shape[1] // 60))), np.float32)
    out = rgb.astype(np.float32); out = 255 - (255 - out) * (255 - 0.55 * blur) / 255
    return out.clip(0, 255).astype(np.uint8)

def org(g, cell, glow=True):
    a = np.repeat(np.repeat(PALETTE[g], cell, 0), cell, 1)
    return Image.fromarray(glowed(a) if glow else a)

def plate(path, scale=1):
    """A plate raters saw (colours on white) -> same colours on the dark background, cropped, glowing."""
    p = np.asarray(Image.open(path).convert("RGB")).astype(np.float32)
    a = np.clip((255 - p.min(2)) / 190, 0, 1)[..., None]
    ys, xs = np.nonzero(a[..., 0] > 0.05); p, a = p[ys.min():ys.max() + 1, xs.min():xs.max() + 1], a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    rgb = (BG * (1 - a) + p * a).astype(np.uint8)
    if scale != 1: rgb = np.repeat(np.repeat(rgb, scale, 0), scale, 1)
    return Image.fromarray(glowed(rgb))

def strips(g, n=3, gap=10):
    """A whole life cut into n consecutive time strips placed side by side (as in the paper's Figure 1)."""
    h, w = g.shape; k = -(-h // n); out = np.zeros((k, n * w + (n - 1) * gap), np.uint8)
    for i in range(n):
        part = g[i * k:(i + 1) * k]; out[:part.shape[0], i * (w + gap):i * (w + gap) + w] = part
    return out

def fit(im, h, w):
    s = min(h / im.height, w / im.width)
    return im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.NEAREST)

# ---------- data ----------
j = lambda p: json.load(open(ROOT / "studies" / p))
S3 = j("rulioorganism_symmetry/stage3_mirror/data/results.json")["primary"]["mean"]
S2 = j("rulioorganism_symmetry/stage2_upright/data/results.json")["primary"]["mean"]
EV3 = j("rulioorganism_2afc_v3/data/results.json")["confirmatory"]["H1_champion_vs_unselected"]["mean"]
ENG = np.load(ROOT / "ports/engines_side_by_side.npz"); ENG_REP = json.load(open(ROOT / "ports/engines_side_by_side.json"))
assert all(ENG_REP["identical_to_rust"].values()) and len(ENG_REP["identical_to_rust"]) == 5
LINEAGE = json.loads(subprocess.run([str(ROOT / "ports/rulio-rs/target/release/rulio"), "evolve", "3", "300", "400"],
                                    capture_output=True, text=True, check=True).stdout)["breakthroughs"]
CHAMPS = R.PILOT["records"]["evolved_sym_long"]
# the whole-life colour plates raters chose every time they saw them (studies/beauty_features/most_chosen.json)
MOST = [x for x in json.load(open(ROOT / "studies/beauty_features/most_chosen.json")) if x["share"] == 1.0 and x["votes"] >= 9][:10]
# Regrow every shown organism from its rule (crisp cells, true colours) rather than reusing the
# downscaled plates. sym_NN = symmetric champion NN; asymmetric ones from their recorded evolve seeds
# (studies/rulioorganism_symmetry/*/stimuli/manifest.csv); edits with the stimulus script's own functions.
CAP = 1500
def champ(i): g, dead = R.grid_of(R.T2O_lut(CHAMPS[i]["genome"]), CAP); assert dead; return g
def asym(seed):
    _, lut = R.evolve((seed, np.arange(125), 2000, CAP)); g, dead = R.grid_of(np.array(lut, np.uint8), CAP); assert dead; return g
_ms = open(ROOT / "scripts/rulioorganism_mirror_stimuli.py").read(); _mns = {"np": np}
exec(_ms[_ms.index("def centre_col"):_ms.index("def mirror_score")], _mns)
assert all(x["plate"].startswith("sym_") for x in MOST)
_G = [champ(int(x["plate"].split("_")[1])) for x in MOST]
GALLERY = [org(g[:300], 2) for g in _G]                                  # first 300 rows, 2 px per cell
CHOICE = [org(strips(_G[i]), 2) for i in (1, 4)]
_p2 = (champ(3), asym(101112))                                           # stage 2 pair 1: sym_03 vs upright_01
_a = asym(100877); _m3 = (_a, _mns["mirror_half"](_a, 56, "right"))      # stage 3 sym_mirror_03
_c = champ(10); _s3 = (_c, _mns["shift_right"](_c, 100))                 # stage 3 sym_champ_02 / asym_shift_02
# check against the stimulus manifests (shape = lifetime x width as shown to raters)
assert _p2[0].shape[0] == 1010 and _p2[1].shape[0] == 1104, (_p2[0].shape, _p2[1].shape)
assert _m3[0].shape[0] == 1230 and _m3[1].shape == (1230, 91), (_m3[0].shape, _m3[1].shape)
assert _s3[0].shape == (1254, 91) and _s3[1].shape == (1354, 91), (_s3[0].shape, _s3[1].shape)
PAIR2 = tuple(org(strips(g), 2) for g in _p2)
def _same_size(a, b):
    h = max(a.shape[0], b.shape[0]); w = max(a.shape[1], b.shape[1])
    pad = lambda g: np.pad(g, ((0, h - g.shape[0]), ((w - g.shape[1]) // 2, w - g.shape[1] - (w - g.shape[1]) // 2)))
    return pad(a), pad(b)
MIRROR = tuple(org(strips(g), 2) for g in _same_size(*_m3))
SHIFT = tuple(org(strips(g), 2) for g in _same_size(*_s3))

# a lineage whose first rows freeze early (studies/essay_themes/lineages.json: seed 70, first 10 rows fixed from the 2nd increase)
CONS = json.loads(subprocess.run([str(ROOT / "ports/rulio-rs/target/release/rulio"), "evolve", "70", "2000", "1500"],
                                 capture_output=True, text=True, check=True).stdout)["breakthroughs"][1:]
CONS_G = [grid(b["genome"], 1500) for b in CONS]
# a matched pair from the colour pilot: champion_01 vs unselected_01 (studies/rulioorganism_v4_pilot/stimuli/pairs.csv)
_v4s = (ROOT / "scripts/rulioorganism_v4_pilot_stimuli.py").read_text()
_v4 = {"__file__": str(ROOT / "scripts/rulioorganism_v4_pilot_stimuli.py"), "__name__": "v4"}
exec(compile(_v4s[:_v4s.index("# ---- render")], "v4_stimuli", "exec"), _v4)
_byname = {x["name"]: x["g"] for x in _v4["champ"] + _v4["used"]}
MATCHED = (org(strips(_byname["champion_01"]), 2), org(strips(_byname["unselected_01"]), 2))
_src = open(ROOT / "scripts/rulioorganism_beauty_features.py").read()
_ns = {"__file__": str(ROOT / "scripts/rulioorganism_beauty_features.py")}; exec(_src[: _src.index("EVOLVED = ")], _ns)
TRAITS = json.load(open(ROOT / "studies/beauty_features/traits.json"))["traits"]
_CG = [grid(m["genome"]) for m in CHAMPS]; _CF = [_ns["features"](g) for g in _CG]
TRAIT_SHOW = [("holes_per_1000", "holes"), ("outline_jaggedness", "ragged edge"), ("texture_fineness", "busy texture"),
              ("complexity", "complexity"), ("colour_entropy", "colour mix"), ("log_aspect", "tall & narrow")]
TRAIT_EX = {}
for k, _ in TRAIT_SHOW:
    o = sorted(range(len(_CF)), key=lambda i: _CF[i][k])
    TRAIT_EX[k] = (org(_CG[o[2]], 2), org(_CG[o[-3]], 2))

# ---------- drawing helpers ----------
def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def canvas(): return Image.new("RGB", (W, H), tuple(BG))
def text(c, xy, s, size, col=TXT, w="regular", anchor="la", alpha=1.0):
    if alpha <= 0: return
    d = ImageDraw.Draw(c, "RGBA"); d.text(xy, s, font=font(size, w), fill=(*col, int(255 * min(1, alpha))), anchor=anchor)
def paste(c, im, cx, y, alpha=1.0, rows=None):
    """Paste centred at cx, top y; `rows` limits the visible rows (growth); alpha fades in."""
    if alpha <= 0: return
    if rows is not None: im = im.crop((0, 0, im.width, max(1, min(im.height, rows))))
    x = int(cx - im.width / 2)
    if alpha >= 1: c.paste(im, (x, int(y)))
    else:
        reg = c.crop((x, int(y), x + im.width, int(y) + im.height)); c.paste(Image.blend(reg, im, alpha), (x, int(y)))
def vignette():
    yy, xx = np.mgrid[0:H, 0:W]; r = np.hypot((xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2))
    return np.clip(1 - 0.35 * np.clip(r - 0.55, 0, 1) ** 1.5, 0, 1)[..., None].astype(np.float32)
VIG = vignette()

def ghost(c, t, k=0):
    """A faint organism drifting upward behind the content: every slide carries a rulioorganism."""
    im = GALLERY[k % len(GALLERY)]; im = fit(im, 1500, 700)
    dim = Image.blend(Image.new("RGB", im.size, tuple(BG)), im, 0.10)
    paste(c, dim, W - 330, 40 - (t * 18) % 300)

# ---------- scenes: draw(t, dur) -> frame ----------
HERO = org(ENG["rust"], 7)
def s_open(t, dur):
    """The title organism grows from its seed cell, one row at a time, zooming out as it widens."""
    c = canvas(); g = ENG["rust"]; n, wd = g.shape; mid = wd // 2
    p = min(1.0, t / (dur * 0.92))
    rows = max(1, int(round(1 + (n - 1) * p ** 2.4)))
    part = g[:rows]; cols = np.nonzero(part.any(0))[0]
    hw = max(3, int(max(mid - cols.min(), cols.max() - mid)) + 2) if len(cols) else 3
    hw = min(hw, mid); view = part[:, mid - hw: mid + hw + 1]
    cs = int(max(4, min(26, 760 // view.shape[1], 940 // max(12, rows))))
    im = org(view, cs)
    if im.height > 960: im = im.crop((0, im.height - 960, im.width, im.height))
    paste(c, im, 1450, 70)
    text(c, (170, 260), "Does blind", 112, w="ultra")
    text(c, (170, 385), "evolution", 112, w="ultra")
    text(c, (170, 510), "produce beauty?", 112, w="ultra")
    text(c, (176, 660), "the example of ruliobiology", 40, ACCENT)
    text(c, (176, 740), "What do people find beautiful", 40, MUTED, alpha=ease((t - 1.8) / 1.0))
    text(c, (176, 792), "in evolved cellular automata?", 40, MUTED, alpha=ease((t - 1.8) / 1.0))
    return c

LIN_IMG = [org(grid(s["genome"], 400), 1, glow=False) for s in LINEAGE]
LIN_IMG = [Image.fromarray(glowed(np.asarray(fit(im, 900, 760)))) for im in LIN_IMG]
def s_evolve(t, dur):
    c = canvas(); n = len(LINEAGE); pos = min(n - 1.0, t / (dur * 0.88) * (n - 1)); k = int(pos); f = ease((pos - k) * 1.6)
    paste(c, LIN_IMG[k], 1260, 1040 - LIN_IMG[k].height - 50, 1 - f if k + 1 < n else 1)
    if k + 1 < n: paste(c, LIN_IMG[k + 1], 1260, 1040 - LIN_IMG[k + 1].height - 50, f)
    cur = LINEAGE[k + 1] if (k + 1 < n and f > 0.5) else LINEAGE[k]
    text(c, (170, 250), "Blind evolution", 64, w="ultra")
    text(c, (170, 330), "for long but finite life", 64, w="ultra")
    text(c, (174, 500), "lifetime", 30, MUTED); text(c, (170, 535), f"{cur['fitness']}", 150, ACCENT, "ultra")
    text(c, (174, 730), f"after {cur['step']} mutations", 30, MUTED)
    for i in range(n):
        x = 176 + i * 34; on = i <= (k + (1 if f > 0.5 else 0))
        ImageDraw.Draw(c).ellipse([x, 830, x + 14, 844], fill=ACCENT if on else (50, 52, 60))
    text(c, (174, 880), "Nothing here aims at beauty.", 30, MUTED, alpha=ease((t - dur * 0.5) / 1.0))
    return c

ENG_NAMES = [("rust", "Rust"), ("lean", "Lean 4"), ("python", "Python (ours)"), ("wolfram", "Wolfram Language"), ("indep", "shimmeringvoid (Python)")]
ENG_IMG = {k: org(ENG[k], 3) for k, _ in ENG_NAMES}
def s_engines(t, dur):
    c = canvas(); fr = ease(t / (dur * 0.62))
    for i, (k, lab) in enumerate(ENG_NAMES):
        cx = 330 + i * 315; im = ENG_IMG[k]
        paste(c, im, cx, 150, rows=int(im.height * fr))
        text(c, (cx, 990), lab, 28, MUTED, "medium", "ma")
    a = ease((t - dur * 0.66) / 0.8)
    text(c, (W // 2, 50), "five engines  ·  one organism", 44, TXT, "ultra", "ma", alpha=1 - a)
    text(c, (W // 2, 50), "identical, cell for cell", 44, ACCENT, "regular", "ma", alpha=a)
    return c

def s_choice(t, dur):
    c = canvas(); a, b = fit(CHOICE[0], 820, 560), fit(CHOICE[1], 820, 560)
    paste(c, a, 940, 140, ease(t / 0.8)); paste(c, b, 1580, 140, ease((t - 0.2) / 0.8))
    if t > 1.4:
        x = 940 if int((t - 1.4) * 1.2) % 2 == 0 else 1580; w = max(a.width, b.width) // 2 + 30
        d = ImageDraw.Draw(c, "RGBA"); d.rounded_rectangle([x - w, 110, x + w, 990], 24, outline=(*ACCENT, 170), width=3)
    text(c, (170, 300), "Which is more", 64, w="ultra"); text(c, (170, 380), "beautiful?", 64, w="ultra")
    n = int(225 * ease((t - 1.0) / 1.8))
    text(c, (170, 520), f"{n}", 190, ACCENT, "ultra", alpha=ease((t - 0.9) / 0.5))
    text(c, (176, 760), "people, five studies,", 34, MUTED, alpha=ease((t - 1.4) / 0.6))
    text(c, (176, 806), "thousands of choices", 34, MUTED, alpha=ease((t - 1.4) / 0.6))
    return c

def s_evidence(t, dur):
    c = canvas(); ghost(c, t, 2)
    text(c, (170, 150), "Does evolution make them more beautiful?", 54, w="ultra")
    rows = [(EV3, "evolved vs. matched", "grey crops"), (0.47, "evolved vs. matched", "whole lives in colour"), (0.54, "Wolfram-like picks", "vs. random champions")]
    for i, (v, a, b) in enumerate(rows):
        x = 190 + i * 560; al = ease((t - 0.5 - i * 1.1) / 0.6)
        text(c, (x, 340), f"{v*100:.1f}%".replace(".0%", "%"), 150, TXT, "ultra", alpha=al)
        text(c, (x + 6, 560), a, 32, MUTED, alpha=al); text(c, (x + 6, 604), b, 32, MUTED, alpha=al)
    text(c, (176, 790), "chance is 50%. A few points at most.", 44, ACCENT, alpha=ease((t - 4.2) / 0.8))
    return c

def s_traits(t, dur):
    c = canvas()
    text(c, (170, 70), "Image traits", 54, w="ultra"); text(c, (176, 150), "share of choices going to the form with more of the trait, pooled across studies", 28, MUTED)
    for i, (k, lab) in enumerate(TRAIT_SHOW):
        al = ease((t - 0.3 - i * 0.45) / 0.5); cx = 300 + i * 265; lo, hi = TRAIT_EX[k]
        paste(c, fit(lo, 520, 105), cx - 62, 250, al); paste(c, fit(hi, 520, 105), cx + 62, 250, al)
        text(c, (cx - 62, 790), "less", 22, MUTED, anchor="ma", alpha=al); text(c, (cx + 62, 790), "more", 22, MUTED, anchor="ma", alpha=al)
        text(c, (cx, 838), lab, 28, TXT, "medium", "ma", alpha=al)
        text(c, (cx, 890), f"{TRAITS[k]['pick_share']*100:.0f}%", 72, ACCENT, "ultra", "ma", alpha=al)
    return c

def s_sym(t, dur):
    c = canvas(); a, b = fit(PAIR2[0], 820, 500), fit(PAIR2[1], 820, 500)
    hh = max(a.height, b.height); y0 = (H - hh - 60) // 2
    paste(c, a, 420, y0 + (hh - a.height), ease(t / 0.8)); paste(c, b, 980, y0 + (hh - b.height), ease((t - 0.3) / 0.8))
    text(c, (420, y0 + hh + 24), "symmetric", 28, MUTED, anchor="ma"); text(c, (980, y0 + hh + 24), "asymmetric, upright", 28, MUTED, anchor="ma")
    v = S2 * ease((t - 1.0) / 1.6)
    text(c, (1330, 330), f"{v*100:.0f}%", 230, ACCENT, "ultra", alpha=ease((t - 0.9) / 0.4))
    text(c, (1342, 640), "chose the symmetric", 40, TXT, alpha=ease((t - 1.6) / 0.6))
    text(c, (1342, 694), "organism", 40, TXT, alpha=ease((t - 1.6) / 0.6))
    return c

def s_same(t, dur):
    c = canvas(); ph = 0.5 + 0.5 * np.sin(2 * np.pi * t / 4.0 - np.pi / 2)    # 0 -> 1 -> 0: original <-> edited
    for cx, (o, e), lab in [(400, MIRROR, "half mirrored"), (930, SHIFT, "half shifted")]:
        o, e = fit(o, 820, 480), fit(e, 820, 480)
        hh = max(o.height, e.height); ww = max(o.width, e.width)
        A = Image.new("RGB", (ww, hh), tuple(BG)); B = A.copy()
        A.paste(o, ((ww - o.width) // 2, 0)); B.paste(e, ((ww - e.width) // 2, 0))
        y0 = (H - hh - 60) // 2; paste(c, Image.blend(A, B, float(ph)), cx, y0, ease(t / 0.8))
        text(c, (cx, y0 + hh + 24), lab, 28, MUTED, anchor="ma")
    text(c, (1250, 150), "the same organism,", 44, TXT, "ultra"); text(c, (1250, 210), "with and without symmetry", 44, TXT, "ultra")
    v = S3 * ease((t - 1.0) / 1.6)
    text(c, (1240, 360), f"{v*100:.1f}%", 190, ACCENT, "ultra", alpha=ease((t - 0.9) / 0.4))
    text(c, (1252, 640), "chose the symmetric version,", 36, TXT, alpha=ease((t - 1.6) / 0.6))
    text(c, (1252, 688), "whether it was added or removed", 36, TXT, alpha=ease((t - 1.6) / 0.6))
    text(c, (1252, 750), "(the edits also changed density and shape)", 28, MUTED, alpha=ease((t - 2.4) / 0.6))
    return c

def s_conserve(t, dur):
    c = canvas(); n = len(CONS); pos = min(n - 1.0, t / (dur * 0.9) * (n - 1)); k = int(pos)
    g = CONS_G[k]; rows, cols = 110, 150
    h, w = g.shape; x0 = max(0, w // 2 - cols // 2); view = g[:rows, x0:x0 + cols]
    im = org(view, 7, glow=False); top = 120
    paste(c, Image.fromarray(glowed(np.asarray(im))), 1260, top)
    d = ImageDraw.Draw(c, "RGBA"); band = 10 * 7
    ink = np.nonzero(view[:10].any(0))[0]; bx0 = (ink.min() - view.shape[1] / 2) * 7 if len(ink) else -60
    bx1 = (ink.max() + 1 - view.shape[1] / 2) * 7 if len(ink) else 60
    d.rectangle([1260 + bx0 - 16, top - 10, 1260 + bx1 + 16, top + band + 10], outline=(*ACCENT, 230), width=3)
    text(c, (170, 250), "Early rows freeze", 64, w="ultra"); text(c, (170, 330), "as evolution goes on", 64, w="ultra")
    text(c, (174, 500), "lifetime", 30, MUTED); text(c, (170, 535), f"{CONS[k]['fitness']}", 150, ACCENT, "ultra")
    text(c, (174, 730), "boxed: the first 10 rows, which soon", 30, MUTED)
    text(c, (174, 772), "stop changing", 30, MUTED)
    text(c, (1260, top + rows * 7 + 30), "first 110 rows shown", 24, MUTED, anchor="ma")
    return c

def s_matched(t, dur):
    c = canvas(); a, b = fit(MATCHED[0], 820, 560), fit(MATCHED[1], 820, 560)
    hh = max(a.height, b.height); y0 = (H - hh - 60) // 2
    paste(c, a, 980, y0 + (hh - a.height), ease(t / 0.8)); paste(c, b, 1580, y0 + (hh - b.height), ease((t - 0.3) / 0.8))
    text(c, (980, y0 + hh + 24), "evolved", 28, MUTED, anchor="ma"); text(c, (1580, y0 + hh + 24), "never evolved", 28, MUTED, anchor="ma")
    text(c, (170, 300), "A fair test", 64, w="ultra")
    for i, line in enumerate(["each evolved organism paired with", "a random rule nobody evolved,", "matched in lifetime, width and ink"]):
        text(c, (176, 440 + i * 52), line, 34, TXT, alpha=ease((t - 0.8 - i * 0.4) / 0.6))
    return c

_ARGUS = None
def argus_mask(h):
    """Darwin's Argus pheasant (Descent of Man, 2nd ed., 1874, fig. 52; public domain), as light lines on dark."""
    global _ARGUS
    if _ARGUS is None:
        g = Image.open(ROOT / "figures/darwin1874_argus.png").convert("L")
        _ARGUS = ImageOps.invert(g.resize((int(g.width * h / g.height), h), Image.LANCZOS))
    return _ARGUS

_DARWIN_ORGS = None
def s_darwin(t, dur):
    """Imagery first: Darwin's displaying pheasant on the left, raters' favourite organisms growing on the right."""
    global _DARWIN_ORGS
    if _DARWIN_ORGS is None:
        _DARWIN_ORGS = [org(_G[k][:300], 3) for k in (2, 0, 4)]
    c = canvas()
    m = argus_mask(820)
    a = ease((t - 0.1) / 1.0) * 0.9
    c.paste(Image.new("RGB", m.size, TXT), (110, 150), m.point(lambda v: int(v * a)))
    text(c, (110, 990), "Argus pheasant displaying, from Darwin's Descent of Man, 1874", 22, MUTED, alpha=a)
    for k, (im, cx) in enumerate(zip(_DARWIN_ORGS, (1100, 1420, 1740))):
        t0 = 1.5 + 1.5 * k
        rows = int(im.height * ease((t - t0) / 5.0))
        if rows > 0: paste(c, im, cx, 140, rows=rows)
    text(c, (W // 2, 40), "Beauty can drive evolution, when something chooses it.", 40, ACCENT, "regular", "ma", alpha=ease((t - 6.5) / 1.0))
    return c

def s_lit(t, dur):
    c = canvas(); ghost(c, t, 5)
    text(c, (170, 170), "Not a new idea", 64, w="ultra")
    items = [("Jacobsen & H\u00f6fel 2002", "symmetry, the strongest predictor of rated beauty"),
             ("Gartus & Leder 2013", "slightly broken symmetry is liked less"),
             ("Bertamini et al. 2019", "symmetrised shapes and faces preferred, landscapes not"),
             ("Leder et al. 2019", "art experts preferred asymmetric, simple patterns")]
    for i, (a, b) in enumerate(items):
        al = ease((t - 0.5 - i * 0.9) / 0.6); y = 330 + i * 140
        text(c, (176, y), a, 36, ACCENT, "medium", alpha=al); text(c, (176, y + 50), b, 34, TXT, alpha=al)
    return c

STRIP = None
def gallery(c, t):
    global STRIP
    if STRIP is None:
        ims = [fit(g, 600, 420) for g in GALLERY]; wsum = sum(i.width for i in ims) + 60 * len(ims)
        STRIP = Image.new("RGB", (wsum * 2, 640), tuple(BG)); x = 0
        for rep in range(2):
            for im in ims: STRIP.paste(im, (x, 640 - im.height)); x += im.width + 60
        STRIP = Image.blend(Image.new("RGB", STRIP.size, tuple(BG)), STRIP, 0.8)
    off = int(t * 55) % (STRIP.width // 2)
    c.paste(STRIP.crop((off, 0, off + W, 640)), (0, 440))

def s_builtin(t, dur):
    c = canvas(); gallery(c, t)
    text(c, (W // 2, 120), "Symmetry is built into the rules from the start.", 52, TXT, "ultra", "ma", alpha=ease(t / 1.0))
    text(c, (W // 2, 210), "The one strong preference came from the design, not from evolution.", 44, ACCENT, "regular", "ma", alpha=ease((t - 2.0) / 1.0))
    return c

def s_question(t, dur):
    c = canvas(); gallery(c, t + 40)
    text(c, (W // 2, 110), "Nearly everyone agreed about symmetry.", 52, TXT, "ultra", "ma", alpha=ease(t / 1.0))
    text(c, (W // 2, 200), "Is beauty more fundamental than the eye of the beholder?", 48, ACCENT, "regular", "ma", alpha=ease((t - 3.5) / 1.0))
    return c

def s_end(t, dur):
    c = canvas(); gallery(c, t + 80)
    text(c, (W // 2, 90), "Does Blind Evolution Produce Beauty?", 72, TXT, "ultra", "ma", alpha=ease(t / 1.0))
    text(c, (W // 2, 200), "The Example of Ruliobiology", 44, ACCENT, "regular", "ma", alpha=ease((t - 0.8) / 1.0))
    text(c, (W // 2, 300), "Full paper on alphaXiv  \u00b7  github.com/fractastical/ruliology-and-beauty", 30, MUTED, anchor="ma", alpha=ease((t - 1.8) / 1.0))
    return c

SCENES = [   # narration: videos/NARRATION.md (lines 2, 4 and 7 each span two slides); "" = music only
    (s_open, "", 5.5),
    (s_darwin, "Darwin suggested that evolution isn't only about survival. Beauty can drive it too: female birds choosing the most beautiful males, over thousands of generations.", 3),
    (s_evolve, "Stephen Wolfram's new ruliobiology evolves organisms made of simple mathematical rules,", 3),
    (s_engines, "and borrows Darwin's phrase, endless forms most beautiful.", 5),
    (s_choice, "But his evolution only rewards living longer. Nothing in it aims at beauty. So we asked: what makes people find these forms beautiful?", 3),
    (s_evidence, "We ran five studies with two hundred and twenty-five people. Evolution added very little.", 3),
    (s_sym, "Only one thing had a large effect: symmetry. People chose the symmetric form about nine times in ten.", 3),
    (s_same, "But symmetry isn't produced by the evolution. It's built into the rules from the start, and Wolfram hand-picks which forms to show.", 3),
    (s_builtin, "So here, the one strong preference came from how the model was designed, not from evolution.", 3),
    (s_traits, "Nearly everyone agreed about symmetry, while nothing else people liked held up across studies.", 5),
    (s_question, "Could it be that beauty is something more fundamental than the eye of the beholder?", 3),
    (s_end, "See the full paper on alphaXiv: Does Blind Evolution Produce Beauty? The Example of Ruliobiology.", 5),
]

def pad_music(seconds, path, sr=48000):
    """Quiet ambient chord (A, E, A, B, C#), slow swells, gentle detune; fades in and out."""
    t = np.arange(int(seconds * sr)) / sr; y = np.zeros_like(t)
    for i, f in enumerate([110.0, 164.81, 220.0, 246.94, 277.18, 329.63]):
        sw = 0.55 + 0.45 * np.sin(2 * np.pi * (0.03 + 0.011 * i) * t + i)
        y += sw * (np.sin(2 * np.pi * f * t) + 0.6 * np.sin(2 * np.pi * f * 1.003 * t + i)) / (1 + 0.4 * i)
    y *= np.clip(t / 3, 0, 1) * np.clip((seconds - t) / 4, 0, 1)
    y = (y / np.abs(y).max() * 0.11 * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as wv:
        wv.setnchannels(1); wv.setsampwidth(2); wv.setframerate(sr); wv.writeframes(y.tobytes())

def main():
    with tempfile.TemporaryDirectory() as td:
        td = Path(td); parts, durs = [], []
        for i, (_, line, mn) in enumerate(SCENES):
            rec = [VOICE_DIR / f"scene_{i:02d}.{ext}" for ext in ("wav", "m4a", "aiff", "mp3") if VOICE_DIR and (VOICE_DIR / f"scene_{i:02d}.{ext}").exists()]
            fx = ""
            if rec: a = rec[0]; fx = "bass=g=6:f=140:w=0.7,acompressor=threshold=-20dB:ratio=2.5:attack=10:release=200,alimiter=limit=0.9,"   # warmer recorded voice
            elif not line:
                a = td / f"silence{i}.wav"; subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", "0.5", str(a)], check=True)
            else: a = td / f"a{i}.aiff"; subprocess.run(["say", "-v", VOICE, "-r", str(RATE), "-o", str(a), line], check=True)
            ad = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(a)],
                                      capture_output=True, text=True, check=True).stdout)
            dur = max(mn, ad + 0.35); durs.append(dur); w = td / f"a{i}.wav"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(a), "-af", f"{fx}adelay=150|150,apad,atrim=0:{dur:.3f}",
                            "-ar", "48000", "-ac", "1", str(w)], check=True)
            parts.append(w); print(f"scene {i}: {dur:.1f}s (speech {ad:.1f}s)", flush=True)
        (td / "al.txt").write_text("".join(f"file '{p}'\n" for p in parts))
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(td / "al.txt"), str(td / "voice.wav")], check=True)
        pad_music(sum(durs), td / "pad.wav")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(td / "voice.wav"), "-i", str(td / "pad.wav"),
                        "-filter_complex", "[0]volume=1.0[v];[1]volume=1.0[m];[v][m]amix=inputs=2:normalize=0", str(td / "audio.wav")], check=True)
        OUT.parent.mkdir(exist_ok=True)
        enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                                "-i", str(td / "audio.wav"), "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.1", "-tag:v", "avc1",
                                "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(OUT)], stdin=subprocess.PIPE)
        thumbs = []; prev_last = None
        for i, ((draw, _, _), dur) in enumerate(zip(SCENES, durs)):
            nf = int(round(dur * FPS))
            for f in range(nf):
                t = f / FPS; fr = np.asarray(draw(t, dur), np.float32) * VIG
                if prev_last is not None and t < 0.6:                       # crossfade from the previous scene
                    a = ease(t / 0.6); fr = prev_last * (1 - a) + fr * a
                if i == len(SCENES) - 1 and t > dur - 1.2: fr *= ease((dur - t) / 1.2)  # fade out
                fr = fr.clip(0, 255).astype(np.uint8); enc.stdin.write(fr.tobytes())
                if f == int(nf * 0.8): thumbs.append(Image.fromarray(fr).resize((W // 4, H // 4)))
            prev_last = np.asarray(draw(dur, dur), np.float32) * VIG
        enc.stdin.close(); enc.wait()
        cols = 3; sheet = Image.new("RGB", (cols * (W // 4 + 10), ((len(thumbs) + cols - 1) // cols) * (H // 4 + 10)), "white")
        for i, im in enumerate(thumbs): sheet.paste(im, ((i % cols) * (W // 4 + 10), (i // cols) * (H // 4 + 10)))
        sheet.save(SHEET)
    tot = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(OUT)], capture_output=True, text=True).stdout.strip()
    print(OUT, tot, "s; contact sheet", SHEET)

if __name__ == "__main__":
    main()
