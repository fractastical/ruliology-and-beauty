#!/usr/bin/env python3
"""
Shared Delphi matplotlib color palette & academic figure styling reading
directly from `assets/brand/tokens.json` (delphi.css light theme).

Uses standard publication-ready academic figure layout (clean centered titles,
no marketing watermarks by default) unified strictly on Delphi color tokens.
"""
from __future__ import annotations

import json
import pathlib
from typing import Dict

HERE = pathlib.Path(__file__).resolve().parent.parent
TOKENS_PATH = HERE / "assets" / "brand" / "tokens.json"
FONTS_DIR = HERE / "assets" / "brand" / "fonts"

TOKENS = json.loads(TOKENS_PATH.read_text(encoding="utf-8"))
C: Dict[str, str] = TOKENS["colors"]

# Semantic regime mapping strictly using Delphi tokens
REGIME_COLORS: Dict[str, str] = {
    "sym_long": C["accent"],          # #315ee7 — primary evolved model / organism
    "evolved_sym_long": C["accent"],
    "scrambled": C["ok"],             # #28694f — silhouette-matched control
    "scrambled_sym": C["ok"],
    "class3": C["warn"],              # #956513 — unbounded chaotic regime
    "unbounded_chaotic": C["warn"],
    "asym_long": C["specimen"],       # #bf3b7f — symmetry-ablation contrast
    "evolved_asym_long": C["specimen"],
    "short_lived": C["ink_3"],        # #60708d — neutral early-breakthrough baseline
    "evolved_sym_short": C["ink_3"],
}


def apply_delphi_style() -> None:
    """Apply clean academic matplotlib rcParams using Delphi color tokens."""
    import matplotlib
    from matplotlib import font_manager

    if FONTS_DIR.exists():
        for ttf in sorted(FONTS_DIR.glob("Inter-*.ttf")):
            font_manager.fontManager.addfont(str(ttf))

    matplotlib.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["Inter", "Helvetica Neue", "DejaVu Sans"],
            "mathtext.fontset": "dejavusans",
            "figure.facecolor": C["paper_2"],
            "axes.facecolor": C["paper_2"],
            "axes.edgecolor": C["rule"],
            "axes.linewidth": 0.85,
            "axes.labelcolor": C["ink_2"],
            "axes.titlecolor": C["ink"],
            "xtick.color": C["ink_2"],
            "ytick.color": C["ink_2"],
            "text.color": C["ink"],
            "grid.color": C["grid"],
            "grid.linewidth": 0.7,
            "grid.alpha": 0.85,
            "legend.frameon": True,
            "legend.facecolor": C["paper_2"],
            "legend.edgecolor": C["rule"],
            "legend.framealpha": 0.95,
            "savefig.facecolor": C["paper_2"],
            "savefig.edgecolor": C["paper_2"],
        }
    )


def stamp_delphi_brand(fig, descriptor: str, branded: bool = False) -> None:
    """Optional brand stamp (off by default for standard academic publication figures)."""
    if not branded:
        return
    from matplotlib.patches import Polygon

    fw, fh = fig.get_size_inches()
    h_fig = 0.028
    w_fig = h_fig * (32.0 / 40.0) * (fh / fw)
    x_mark = 0.922 - w_fig
    y_mark = 0.952

    ax_m = fig.add_axes([x_mark, y_mark, w_fig, h_fig], zorder=20)
    ax_m.set_xlim(0, 32)
    ax_m.set_ylim(40, 0)
    ax_m.axis("off")

    outer = Polygon(
        [(16, 2), (30, 29), (16, 37), (2, 29)],
        closed=True,
        facecolor="none",
        edgecolor=C["accent"],
        linewidth=1.15,
        joinstyle="round",
    )
    ax_m.add_patch(outer)
    for seg in [
        [(16, 2), (16, 37)],
        [(2, 29), (16, 21), (30, 29)],
        [(5, 23), (16, 17), (27, 23)],
        [(9, 16), (16, 12), (23, 16)],
        [(2, 29), (16, 31), (30, 29)],
    ]:
        ax_m.plot([p[0] for p in seg], [p[1] for p in seg], color=C["accent"], linewidth=0.72, alpha=0.75)

    fig.text(0.928, y_mark + h_fig * 0.48, TOKENS["wordmark"], ha="left", va="center", fontsize=9.5, fontweight="bold", color=C["ink"])
    fig.text(0.02, 0.012, f"{TOKENS['footer']}  \u00b7  {descriptor}", ha="left", va="bottom", fontsize=7.6, color=C["ink_3"])
