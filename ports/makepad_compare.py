#!/usr/bin/env python3
"""Compare what Makepad puts on screen with the plates the study used.

For each view (seed, palette, texture filter, pixels per cell, display scale) this launches
the Makepad viewer off screen, grabs one frame through Makepad's own frame capture, crops the
plate out of it, and compares it pixel for pixel with:

  * the Rust headless plate (ports/rulio-rs), magnified by pixel replication to the same size;
  * the study plate itself (studies/rulioorganism_2afc_v2/plates), when that seed is one of
    the plates and the view is the study's own (greys, one pixel per cell).

Run from the repository root, after the builds listed in ports/makepad_grab.sh:

  uv run --with numpy --with pillow python3 ports/makepad_compare.py

Writes ports/makepad_grabs/*.png, ports/makepad_report.json and
ports/renderer_comparison.png (a magnified detail of each view, side by side).
"""
from __future__ import annotations

import json
import pathlib
import re
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = pathlib.Path(__file__).resolve().parent.parent
RULIO = HERE / "ports" / "rulio-rs" / "target" / "release" / "rulio"
GRABS = HERE / "ports" / "makepad_grabs"
STUDY = HERE / "studies" / "rulioorganism_2afc_v2"
N_MUT, CAP, CANVAS = 2000, 1500, 512

# (seed, palette, filter, physical pixels per cell, display scale)
VIEWS = [
    (3, "mono", "nearest", 1, 1),
    (3, "mono", "linear", 1, 1),
    (3, "mono", "nearest", 2, 2),
    (3, "mono", "linear", 2, 2),
    (3, "mono", "nearest", 3, 3),
    (3, "mono", "linear", 3, 3),
    (3, "earth", "nearest", 1, 1),
    (1, "mono", "nearest", 1, 2),
    (9, "mono", "nearest", 1, 1),
]


def rust(*args: str) -> str:
    return subprocess.run([str(RULIO), *args], capture_output=True, text=True, check=True).stdout.strip()


def main() -> int:
    GRABS.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((STUDY / "plates_manifest.json").read_text())
    study_plate = {p["source"]: p["plate_id"] for p in manifest if p["regime"] == "sym_long"}
    genomes: dict[int, str] = {}
    rows, details = [], []

    for seed, palette, filt, cell, dpi in VIEWS:
        name = f"seed{seed}_{palette}_{filt}_c{cell}_dpi{dpi}"
        grab_path = GRABS / f"{name}.png"
        out = subprocess.run(
            [str(HERE / "ports" / "makepad_grab.sh"), str(grab_path), str(seed), palette, filt, str(cell), str(dpi)],
            capture_output=True, text=True, check=True).stdout
        m = re.search(r"x=(\d+) y=(\d+) side=(\d+)", out)
        x, y, side = (int(v) for v in m.groups())
        grab = Image.open(grab_path).convert("RGB")
        if x + side > grab.width or y + side > grab.height:
            # The viewer's window is 1100 x 700 points; a plate larger than that is cut off.
            print(f"{name}: the plate ({side}px) does not fit in the {grab.width}x{grab.height} window; skipped")
            continue
        crop = np.asarray(grab.crop((x, y, x + side, y + side)))

        if seed not in genomes:
            genomes[seed] = json.loads(rust("evolve", str(seed), str(N_MUT), str(CAP)))["genome"]
        ref_path = GRABS / f"_ref_{name}.png"
        rust("plate", genomes[seed], str(CAP), str(ref_path), "--palette", palette, "--scale", str(cell))
        ref = np.asarray(Image.open(ref_path).convert("RGB"))
        ref_path.unlink()

        diff = np.abs(crop.astype(int) - ref.astype(int)).max(axis=2) if crop.shape == ref.shape else None
        row = {
            "view": name, "seed": seed, "palette": palette, "filter": filt, "px_per_cell": cell, "display_scale": dpi,
            "grab_px": list(grab.size), "plate_px": side,
            "expected_plate_px": CANVAS * cell,
            "identical_to_rust_plate": bool(diff is not None and diff.max() == 0),
            "pixels_differing": None if diff is None else int((diff > 0).sum()),
            "pixels_total": int(side * side),
            "largest_channel_difference": None if diff is None else int(diff.max()),
            "distinct_colours_in_plate": int(len(np.unique(crop.reshape(-1, 3), axis=0))),
        }
        pid = study_plate.get(f"seed{seed}")
        if pid and palette == "mono" and cell == 1:
            theirs = np.asarray(Image.open(STUDY / "plates" / f"{pid}.png").convert("RGB"))
            row["study_plate"] = pid
            row["identical_to_study_plate"] = bool(crop.shape == theirs.shape and (crop == theirs).all())
        rows.append(row)
        print(f"{name:<32} plate {side:>4}px  differing {row['pixels_differing']:>7} of {row['pixels_total']:>7}"
              f"  max diff {row['largest_channel_difference']:>3}  colours {row['distinct_colours_in_plate']:>4}"
              f"  {'IDENTICAL' if row['identical_to_rust_plate'] else 'differs'}"
              + (f"  study {pid}: {'IDENTICAL' if row['identical_to_study_plate'] else 'differs'}" if "study_plate" in row else ""))

        # A 40 x 40 cell detail near the organism's top, for the side-by-side picture.
        if seed == 3 and palette == "mono":
            c0x, c0y, n = 236, 60, 40
            det = Image.fromarray(crop[c0y * cell:(c0y + n) * cell, c0x * cell:(c0x + n) * cell])
            details.append((f"Makepad, {filt}, {cell} px per cell", det.resize((n * 6, n * 6), Image.NEAREST)))

    (HERE / "ports" / "makepad_report.json").write_text(json.dumps({"views": rows}, indent=1) + "\n")

    # Side-by-side: the study's own rendering of the same detail first, then each Makepad view.
    ref_path = GRABS / "_ref_detail.png"
    rust("plate", genomes[3], str(CAP), str(ref_path))
    ref = Image.open(ref_path).convert("RGB")
    ref_path.unlink()
    panels = [("Python / Rust plate (as in the study)", ref.crop((236, 60, 276, 100)).resize((240, 240), Image.NEAREST))] + details
    pad, label_h = 12, 34
    cols = 4
    n_rows = -(-len(panels) // cols)
    sheet = Image.new("RGB", (cols * (240 + pad) + pad, n_rows * (240 + label_h + pad) + pad), (255, 255, 255))
    d = ImageDraw.Draw(sheet)
    for i, (label, im) in enumerate(panels):
        px = pad + (i % cols) * (240 + pad)
        py = pad + (i // cols) * (240 + label_h + pad)
        d.text((px, py), label, fill=(23, 41, 69))
        d.text((px, py + 14), "40 x 40 cells, shown 6x", fill=(96, 112, 141))
        sheet.paste(im, (px, py + label_h))
        d.rectangle([px - 1, py + label_h - 1, px + 240, py + label_h + 240], outline=(203, 215, 236))
    sheet.save(HERE / "ports" / "renderer_comparison.png")
    print("wrote ports/makepad_report.json and ports/renderer_comparison.png")
    return 0


if __name__ == "__main__":
    sys.exit(main())
