#!/usr/bin/env python3
# /// script
# requires-python = ">=3.13"
# dependencies = ["numpy==2.5.5", "scipy==1.18.1", "pillow==13.0.0", "matplotlib", "pandas", "statsmodels", "scikit-learn"]
# ///
"""~70-second narrated summary video of the rulioorganism aesthetics paper.

Every frame is drawn from real data: organisms grown by our engines, the five-engine comparison in
ports/engines_side_by_side.npz (run ports/engines_side_by_side.py first), the lineage's breakthroughs
from the Rust port, and the studies' results files. Narration: macOS `say`. Assembly: ffmpeg.
Output: videos/rulioorganism_summary.mp4 (1920x1080, 30 fps, H.264/AAC).
"""
import json, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import rulioorganism_reanalysis as R  # noqa: E402

OUT = ROOT / "videos/rulioorganism_summary.mp4"
W, H, FPS = 1920, 1080, 30
INK, MUTED, ACCENT, BG = (24, 24, 28), (105, 105, 112), (32, 93, 159), (250, 249, 246)
PALETTE = np.array([[250, 249, 246], [15, 206, 172], [124, 77, 251], [249, 202, 6], [238, 80, 7]], np.uint8)  # essay colours, bg = slide
VOICE, RATE = "Samantha", 166
FONT = "/System/Library/Fonts/Helvetica.ttc"
F = {}
def font(size, bold=False):
    return F.setdefault((size, bold), ImageFont.truetype(FONT, size, index=1 if bold else 0))

R.compile_engine()
def grid(genome, cap=1500):
    g, _ = R.grid_of(np.asarray(R.T2O_lut([int(c) for c in genome] if isinstance(genome, str) else genome), np.uint8), cap); return g
def organism_img(g, cell):
    return Image.fromarray(PALETTE[g]).resize((g.shape[1] * cell, g.shape[0] * cell), Image.NEAREST)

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
# edges: the whole-life colour plates raters chose most often (studies/beauty_features/most_chosen.json;
# run scripts/rulioorganism_most_chosen.py first). Every one shown won every time it appeared (9-10 votes).
def plate_crop(path):
    a = np.asarray(Image.open(ROOT / path).convert("RGB")).copy(); ink = a.min(2) < 240
    ys, xs = np.nonzero(ink); a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    a[a.min(2) >= 240] = BG; return Image.fromarray(a)
MOST = [x for x in json.load(open(ROOT / "studies/beauty_features/most_chosen.json")) if x["share"] == 1.0 and x["votes"] >= 9][:12]
BORDER = [plate_crop(x["png"]) for x in MOST]

# trait examples: our champions with the lowest and highest value of each trait (same measures as the paper)
_src = open(ROOT / "scripts/rulioorganism_beauty_features.py").read()
_ns = {"__file__": str(ROOT / "scripts/rulioorganism_beauty_features.py")}; exec(_src[: _src.index("EVOLVED = ")], _ns)
TRAITS = json.load(open(ROOT / "studies/beauty_features/traits.json"))["traits"]
_CG = [grid(m["genome"]) for m in CHAMPS]
_CF = [_ns["features"](g) for g in _CG]
TRAIT_SHOW = [("holes_per_1000", "Holes / speckle"), ("outline_jaggedness", "Ragged outline"), ("texture_fineness", "Busy texture"),
              ("complexity", "Complexity"), ("colour_entropy", "Mixed colours"), ("log_aspect", "Tall and narrow")]
TRAIT_EX = {}
for k, _ in TRAIT_SHOW:
    order = sorted(range(len(_CF)), key=lambda i: _CF[i][k])
    TRAIT_EX[k] = (organism_img(_CG[order[2]], 1), organism_img(_CG[order[-3]], 1))  # near the extremes, not outliers

# ---------- border: organisms growing down both edges, every frame ----------
def border(c, t):
    for side in (0, 1):
        x = 18 if side == 0 else W - 18 - 150
        y = -int((t * 60) % 2000) if side == 0 else -int((t * 60 + 1000) % 2000)
        k = side
        while y < H:
            im = BORDER[k % len(BORDER)]; im = im.resize((150, max(1, int(im.height * 150 / im.width))) if im.width > 150 else im.size, Image.NEAREST)
            c.paste(im, (x + (150 - im.width) // 2, y)); y += im.height + 40; k += 2
    d = ImageDraw.Draw(c, "RGBA")
    d.rectangle([0, 0, 190, H], fill=(250, 249, 246, 40)); d.rectangle([W - 190, 0, W, H], fill=(250, 249, 246, 40))

def base(t):
    c = Image.new("RGB", (W, H), BG); border(c, t); return c

def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)

def grow_paste(c, img, x, y, frac, max_h):
    """Paste the first `frac` of an organism's rows (growth from seed), scaled to max_h total height."""
    s = max_h / img.height; full = img.resize((max(1, int(img.width * s)), max_h), Image.NEAREST)
    rows = max(1, int(full.height * frac)); c.paste(full.crop((0, 0, full.width, rows)), (x - full.width // 2, y))
    return full.width

def text(d, xy, s, size, col=INK, bold=False, anchor="la"):
    d.text(xy, s, font=font(size, bold), fill=col, anchor=anchor)

# ---------- scenes: (draw(t, dur) -> frame, narration, minimum seconds) ----------
HERO = organism_img(ENG["rust"], 4)

def s_open(t, dur):
    c = base(t); d = ImageDraw.Draw(c)
    grow_paste(c, HERO, 1400, 70, ease(t / 3.0), 940)
    text(d, (260, 330), "Ruliology", 120, bold=True); text(d, (260, 470), "and Beauty", 120, bold=True)
    text(d, (265, 640), "What do people find beautiful", 46, MUTED); text(d, (265, 700), "in evolved cellular automata?", 46, MUTED)
    return c

def s_evolve(t, dur):
    c = base(t); d = ImageDraw.Draw(c)
    text(d, (260, 90), "Blind evolution for long but finite life", 52, bold=True)
    stages = LINEAGE; n = len(stages); k = min(n - 1, int(t / (dur * 0.85) * n))
    cur = stages[k]; g = grid(cur["genome"], 400)
    img = organism_img(g, 1)
    sc = min(3.2, 860 / max(1, img.height), 700 / max(1, img.width))
    big = img.resize((max(1, int(img.width * sc)), max(1, int(img.height * sc))), Image.NEAREST)
    c.paste(big, (1180 - big.width // 2, 190))
    text(d, (265, 260), f"mutation {cur['step']}", 64, ACCENT, True)
    text(d, (265, 350), f"lives {cur['fitness']} steps", 64, INK, True)
    text(d, (265, 480), "Change one entry of the rule at random;", 38, MUTED)
    text(d, (265, 530), "keep it if the pattern lives at least as long.", 38, MUTED)
    text(d, (265, 580), "Nothing here aims at beauty.", 38, MUTED)
    for i, s in enumerate(stages):  # lifetime ladder
        x = 265 + i * 52; h = int(220 * np.log1p(s["fitness"]) / np.log1p(271))
        d.rectangle([x, 900 - h, x + 36, 900], fill=ACCENT if i <= k else (215, 215, 220))
    text(d, (265, 915), "lifetime at each improvement (log scale)", 28, MUTED)
    return c

ENG_NAMES = [("rust", "Rust"), ("lean", "Lean 4"), ("python", "Python / NumPy"), ("wolfram", "Wolfram Language*"), ("indep", "Independent public\nimplementation")]
ENG_IMG = {k: organism_img(ENG[k], 1) for k, _ in ENG_NAMES}

def s_engines(t, dur):
    c = base(t); d = ImageDraw.Draw(c)
    text(d, (260, 70), "Five engines, one organism", 52, bold=True)
    frac = ease(t / (dur * 0.7))
    for i, (k, lab) in enumerate(ENG_NAMES):
        cx = 380 + i * 290
        grow_paste(c, ENG_IMG[k], cx, 190, frac, 720)
        for j_, line in enumerate(lab.split("\n")):
            text(d, (cx, 925 + j_ * 34), line, 28, INK, True, "ma")
    if t > dur * 0.72:
        a = int(255 * ease((t - dur * 0.72) / 0.5))
        d2 = ImageDraw.Draw(c, "RGBA"); d2.rounded_rectangle([560, 470, 1360, 600], 20, fill=(255, 255, 255, a))
        d2.text((960, 535), f"identical, cell for cell ({ENG['rust'].shape[0]} x {ENG['rust'].shape[1]})", font=font(42, True), fill=(32, 93, 159, a), anchor="mm")
    text(d, (260, 1030), "*run under the open-source Mathics3 interpreter", 22, MUTED)
    return c

def s_raters(t, dur):
    c = base(t); d = ImageDraw.Draw(c)
    text(d, (260, 170), "Five forced-choice studies", 52, MUTED, True)
    n = int(225 * ease(t / 1.6)); text(d, (250, 260), f"{n}", 260, ACCENT, True)
    text(d, (265, 600), "people on Prolific, each picking the", 48); text(d, (265, 665), "more beautiful of two forms", 48)
    text(d, (265, 960), "Along the edges: forms raters chose every time they saw them.", 28, MUTED)
    a, b = BORDER[1], BORDER[4]
    for i, im in enumerate((a, b)):
        s = 640 / im.height; im2 = im.resize((max(1, int(im.width * s)), 640), Image.NEAREST)
        x = 1180 + i * 330; c.paste(im2, (x - im2.width // 2, 220))
    if t > 1.2:
        x = 1180 + (330 if int(t * 1.5) % 2 else 0)
        d.rounded_rectangle([x - 150, 200, x + 150, 880], 18, outline=ACCENT, width=6)
    return c

def s_evidence(t, dur):
    c = base(t); d = ImageDraw.Draw(c)
    text(d, (260, 110), "Does evolution make them more beautiful?", 52, bold=True)
    rows = [("Evolved vs. matched, grey crops", EV3), ("Evolved vs. matched, colour", 0.47), ("Wolfram-like picks vs. random", 0.54)]
    x0, x1 = 980, 1640; sx = lambda v: x0 + (v - 0.3) / 0.7 * (x1 - x0)
    d.line([sx(0.5), 230, sx(0.5), 790], fill=(160, 160, 160), width=3); text(d, (sx(0.5), 200), "chance 50%", 28, MUTED, anchor="ma")
    for i, (lab, v) in enumerate(rows):
        if t < 0.5 + i * 1.6: break
        y = 300 + i * 140; text(d, (265, y - 22), lab, 36)
        d.line([x0, y, x1, y], fill=(225, 225, 225), width=2)
        if v is None:
            d.rectangle([sx(0.455), y - 10, sx(0.52), y + 10], fill=(140, 140, 150)); text(d, (sx(0.56), y - 22), "a few points", 36, INK, True)
        else:
            d.ellipse([sx(v) - 18, y - 18, sx(v) + 18, y + 18], fill=(110, 110, 118)); text(d, (sx(v) + 34, y - 24), f"{v*100:.1f}%".replace(".0%", "%"), 40, INK, True)
    if t > 0.5 + 3 * 1.6: text(d, (265, 760), "Nothing reliable.", 56, ACCENT, True)
    return c

def fit_h(im, h, maxw):
    s = min(h / im.height, maxw / im.width); return im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.NEAREST)

def s_traits(t, dur):
    c = base(t); d = ImageDraw.Draw(c)
    text(d, (260, 70), "Image traits: less vs. more", 52, bold=True)
    text(d, (260, 140), "share of choices going to the form with more of the trait (all studies pooled)", 30, MUTED)
    for i, (k, lab) in enumerate(TRAIT_SHOW):
        if t < 0.3 + i * 0.55: break
        cx = 345 + i * 238; lo, hi = TRAIT_EX[k]
        a, b = fit_h(lo, 440, 100), fit_h(hi, 440, 100)
        c.paste(a, (cx - 58 - a.width // 2, 230)); c.paste(b, (cx + 58 - b.width // 2, 230))
        text(d, (cx - 58, 685), "less", 24, MUTED, anchor="ma"); text(d, (cx + 58, 685), "more", 24, MUTED, anchor="ma")
        text(d, (cx, 735), lab, 28, INK, True, "ma")
        v = TRAITS[k]["pick_share"]; text(d, (cx, 790), f"{v*100:.0f}%", 64, ACCENT if abs(v - 0.5) > 0.03 else INK, True, "ma")
    if t > 0.3 + 6 * 0.55 + 0.6:
        text(d, (260, 930), "Each moved choices by a few points at most. Examples are our evolved champions.", 34, INK)
    return c

def pairs_scene(title, img_path, value, sub, digits=True):
    strip = Image.open(img_path).convert("RGB")
    def f(t, dur):
        c = base(t); d = ImageDraw.Draw(c)
        text(d, (260, 80), title, 52, bold=True)
        s = 1380 / strip.width; im = strip.resize((1380, int(strip.height * s)), Image.LANCZOS)
        c.paste(im, (270, 170))
        v = value * ease((t - 0.8) / 1.4); text(d, (260, 760), f"{v*100:.1f}%" if digits else f"{v*100:.0f}%", 150, ACCENT, True)
        text(d, (900, 790), sub[0], 42); text(d, (900, 850), sub[1], 42)
        return c
    return f

def s_end(t, dur):
    c = base(t); d = ImageDraw.Draw(c)
    text(d, (260, 300), "Symmetry is built into the rules", 70, bold=True)
    text(d, (260, 390), "by the modeller. Evolution can't", 70, bold=True)
    text(d, (260, 480), "produce it or lose it.", 70, bold=True)
    if t > 2.2:
        text(d, (260, 650), "What makes these forms beautiful", 54, ACCENT); text(d, (260, 720), "is a design choice, not evolution.", 54, ACCENT)
    text(d, (260, 960), "Paper, data and code: Ruliology and Beauty", 30, MUTED)
    return c

SCENES = [
    (s_open, "Do evolved cellular automata look beautiful? We tested it.", 3.5),
    (s_evolve, "Stephen Wolfram evolves simple rules for long, but finite, life. Keep any mutation that lives longer, and a form, a rulioorganism, grows. Nothing aims at beauty.", 9),
    (s_engines, "We built the model in five engines: Rust, Lean, Python, Wolfram Language, and an independent public version. All five grow the same organism, cell for cell.", 9),
    (s_raters, "Then two hundred and twenty-five people picked the more beautiful of two forms.", 6),
    (s_evidence, "Evolved forms barely beat matched, unevolved ones: fifty-three percent, and forty-seven in colour. Hand-picked forms did no better.", 7),
    (s_traits, "We also measured image traits: holes, ragged outlines, busy texture, complexity, colour mix and shape. Each moved choices by only a few points.", 7),
    (pairs_scene("Symmetric vs. asymmetric organisms", ROOT / "figures/rulioorganism_symmetry_upright_pairs.png", S2,
                 ["chose the symmetric organism,", "even when the other stood upright"], digits=False),
     "But symmetric organisms won about nine times in ten, even upright ones.", 6.5),
    (pairs_scene("The same organism, with and without symmetry", ROOT / "figures/rulioorganism_symmetry_mirror_pairs.png", S3,
                 ["chose the symmetric version, whether", "symmetry was added or removed"]),
     "Even for the very same organism, mirrored, or with its symmetry broken: ninety-two percent.", 6),
    (s_end, "And symmetry is built into the rules by the modeller. What makes these forms beautiful is a design choice, not evolution.", 8.5),
]

def main():
    with tempfile.TemporaryDirectory() as td:
        td = Path(td); audio_parts, durs = [], []
        for i, (_, line, mn) in enumerate(SCENES):
            a = td / f"a{i}.aiff"; subprocess.run(["say", "-v", VOICE, "-r", str(RATE), "-o", str(a), line], check=True)
            ad = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(a)],
                                      capture_output=True, text=True, check=True).stdout)
            dur = max(mn, ad + 0.5); durs.append(dur)
            w = td / f"a{i}.wav"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(a), "-af", f"adelay=150|150,apad,atrim=0:{dur:.3f}", "-ar", "48000", "-ac", "1", str(w)], check=True)
            audio_parts.append(w); print(f"scene {i}: {dur:.1f}s (speech {ad:.1f}s)", flush=True)
        (td / "al.txt").write_text("".join(f"file '{p}'\n" for p in audio_parts))
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(td / "al.txt"), str(td / "audio.wav")], check=True)
        OUT.parent.mkdir(exist_ok=True)
        enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                                "-i", str(td / "audio.wav"), "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
                                "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(OUT)], stdin=subprocess.PIPE)
        T = 0.0; thumbs = []
        for i, ((draw, _, _), dur) in enumerate(zip(SCENES, durs)):
            nf = int(round(dur * FPS))
            for f in range(nf):
                t = f / FPS; fr = draw(t, dur)
                fade = min(1.0, t / 0.25, (dur - t) / 0.25)
                if fade < 1: fr = Image.blend(Image.new("RGB", (W, H), BG), fr, max(0.0, fade))
                enc.stdin.write(fr.tobytes())
                if f == int(nf * 0.8): thumbs.append(fr.resize((W // 4, H // 4)))
            T += dur
        enc.stdin.close(); enc.wait()
        sheet = Image.new("RGB", (W // 4 * 4 + 30, H // 4 * 2 + 10), "white")
        for i, im in enumerate(thumbs): sheet.paste(im, ((i % 4) * (W // 4 + 10), (i // 4) * (H // 4 + 10)))
        sheet.save(Path(tempfile.gettempdir()) / "rulio_video_frames.png")
    tot = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(OUT)], capture_output=True, text=True).stdout.strip()
    print(OUT, tot, "s")

if __name__ == "__main__":
    main()
