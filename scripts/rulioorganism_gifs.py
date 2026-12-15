#!/usr/bin/env python3
# /// script
# requires-python = ">=3.13"
# dependencies = ["numpy==2.5.5", "scipy==1.18.1", "pillow==13.0.0", "matplotlib", "pandas", "statsmodels", "scikit-learn"]
# ///
"""Small animated GIFs of key scenes of the summary video, for the repository README.

Renders scenes straight from scripts/rulioorganism_video.py (same organisms and drawing code) at 640x360,
12 fps, then palettes them with ffmpeg. Output: videos/gif/*.gif
"""
import runpy, subprocess, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
V = runpy.run_path(str(ROOT / "scripts/rulioorganism_video.py"), run_name="video")
OUT = ROOT / "videos/gif"; OUT.mkdir(parents=True, exist_ok=True)
GW, GH, GFPS = 640, 360, 12
CLIPS = [("evolution", "s_evolve", 8.0), ("rows_freeze", "s_conserve", 6.0),
         ("five_engines", "s_engines", 6.0), ("same_organism_symmetry", "s_same", 7.0)]

for name, fn, dur in CLIPS:
    draw = V[fn]; n = int(dur * GFPS)
    with tempfile.TemporaryDirectory() as td:
        for k in range(n):
            im = draw(k / GFPS, dur).convert("RGB").resize((GW, GH), V["Image"].LANCZOS)
            im.save(f"{td}/f{k:04d}.png")
        gif = OUT / f"{name}.gif"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(GFPS), "-i", f"{td}/f%04d.png",
                        "-vf", "split[a][b];[a]palettegen=max_colors=128:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle",
                        "-loop", "0", str(gif)], check=True)
        print(gif, f"{gif.stat().st_size / 1e6:.1f} MB", flush=True)
