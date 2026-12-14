#!/usr/bin/env python3
"""Check the Rust rulioorganism port against the three references it was ported from.

  A. Lean  `evolve`   : stdout identical, byte for byte.
  B. Lean  `develop`  : every stage (offset and cells) identical; used orbits equal as sets.
  C. Pilot data       : every long-lived symmetric record re-evolved from its seed gives the
                        recorded genome and lifetime.
  D. Python           : `evolve_asymmetric` for the study's asymmetric seeds gives the same table.
  E. Study plates     : each plate the Rust renderer can rebuild (sym_long, asym_long,
                        short_lived) decodes to the same pixels as the plate participants saw.

Not covered: the `scrambled` and `class3` plates. Both are drawn with NumPy's generator
(`default_rng(20261210)`), which this port does not reimplement.

Run from the repository root:

  cargo build --release --manifest-path ports/rulio-rs/Cargo.toml
  uv run --with numpy --with scipy --with matplotlib --with pillow python3 ports/crosscheck.py

Writes ports/crosscheck_report.json. Exits non-zero on any mismatch.
"""
from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import tempfile
import time

HERE = pathlib.Path(__file__).resolve().parent.parent
RULIO = HERE / "ports" / "rulio-rs" / "target" / "release" / "rulio"
LEAN_FILE = HERE.parent / "infinitemorphospace" / "morphoeval" / "lean" / "Ruliobiology.lean"
STUDY = HERE / "studies" / "rulioorganism_2afc_v2"
PILOT = HERE / "data" / "rulioorganism_aesthetics_pilot.json"

LEAN_SEEDS = [1, 2, 3, 7, 11]
LEAN_NMUT, LEAN_CAP = 300, 400
N_MUT, CAP = 2000, 1500


def rust(*args: str) -> str:
    return subprocess.run([str(RULIO), *args], capture_output=True, text=True, check=True).stdout.strip()


def lean(*args: str) -> str:
    out = subprocess.run(["lean", "--run", str(LEAN_FILE), *args], capture_output=True, text=True, check=True)
    return out.stdout.splitlines()[0].strip()


def main() -> int:
    if not RULIO.exists():
        print(f"build the port first: {RULIO} is missing", file=sys.stderr)
        return 2
    report: dict = {"date": time.strftime("%Y-%m-%d"), "checks": {}}
    failures: list[str] = []

    def record(name: str, checked: int, mismatches: list, note: str = "") -> None:
        report["checks"][name] = {"checked": checked, "mismatches": len(mismatches), "detail": mismatches[:10], "note": note}
        status = "ok" if not mismatches else "MISMATCH"
        print(f"{name:<34} {checked:>4} checked  {len(mismatches):>3} mismatches  {status}  {note}")
        if mismatches:
            failures.append(name)

    # A. Lean evolve ------------------------------------------------------------------
    bad = []
    lean_genomes = {}
    for s in LEAN_SEEDS:
        a, b = lean("evolve", str(s), str(LEAN_NMUT), str(LEAN_CAP)), rust("evolve", str(s), str(LEAN_NMUT), str(LEAN_CAP))
        lean_genomes[s] = json.loads(a)
        if a != b:
            bad.append(f"seed {s}")
    record("A lean evolve (stdout identical)", len(LEAN_SEEDS), bad, f"seeds {LEAN_SEEDS}, {LEAN_NMUT} mutations, cap {LEAN_CAP}")

    # B. Lean develop -----------------------------------------------------------------
    bad = []
    n_stages = 0
    for s in LEAN_SEEDS:
        g = lean_genomes[s]["genome"]
        a = json.loads(lean("develop", g, str(LEAN_CAP)))
        b = json.loads(rust("develop", g, str(LEAN_CAP)))
        n_stages += len(a["stages"])
        same = (a["stages"] == b["stages"] and sorted(a["used_orbits"]) == b["used_orbits"]
                and all(a[k] == b[k] for k in ("terminated", "lifetime", "fitness", "max_width", "cap", "genome")))
        if not same:
            bad.append(f"seed {s}")
    record("B lean develop (all stages)", len(LEAN_SEEDS), bad, f"{n_stages} stages compared")

    # C. Pilot records ----------------------------------------------------------------
    pilot = json.loads(PILOT.read_text())
    recs = pilot["records"]["evolved_sym_long"]
    bad = []
    for r in recs:
        out = json.loads(rust("evolve", str(r["seed"]), str(N_MUT), str(CAP)))
        if out["genome"] != r["genome"] or out["fitness"] != r["height"]:
            bad.append(f"seed {r['seed']}")
    record("C pilot sym_long records", len(recs), bad, f"{N_MUT} mutations, cap {CAP}; genome and lifetime")

    # D/E need the manifest and the Python engine --------------------------------------
    manifest = json.loads((STUDY / "plates_manifest.json").read_text())
    by_seed = {r["seed"]: r for r in recs}

    sys.argv.append("--replot")  # skips the pilot script's heavy metric imports
    sys.path.insert(0, str(HERE / "scripts"))
    import rulioorganism_aesthetics_pilot as P  # noqa: E402
    from PIL import Image  # noqa: E402

    asym_plates = [p for p in manifest if p["regime"] == "asym_long"]
    asym_lut = {}
    bad = []
    for p in asym_plates:
        seed = int(p["source"].removeprefix("seed"))
        py = P.evolve_asymmetric(seed, N_MUT, CAP)
        rs = json.loads(rust("evolve-asym", str(seed), str(N_MUT), str(CAP)))
        asym_lut[p["plate_id"]] = rs["lut"]
        py_breaks = [[b[0], b[1], b[2]] for b in py["breakthroughs"]]
        rs_breaks = [[b["step"], b["fitness"], b["genome"]] for b in rs["breakthroughs"]]
        if py["lut"] != rs["lut"] or py["fitness"] != rs["fitness"] or py_breaks != rs_breaks:
            bad.append(f"seed {seed}")
    record("D python evolve_asymmetric", len(asym_plates), bad, "table, fitness and breakthroughs")

    # E. Plates -----------------------------------------------------------------------
    bad = []
    checked = 0
    skipped = {"scrambled": 0, "class3": 0}
    with tempfile.TemporaryDirectory() as tmp:
        for p in manifest:
            regime, pid = p["regime"], p["plate_id"]
            if regime in skipped:
                skipped[regime] += 1
                continue
            if regime == "sym_long":
                rule = by_seed[int(p["source"].removeprefix("seed"))]["genome"]
            elif regime == "asym_long":
                rule = asym_lut[pid]
            else:  # short_lived: "seed17_L11" is the first breakthrough of that seed with 10 <= L < 50
                seed_s, life_s = p["source"].split("_L")
                lin = json.loads(rust("evolve", seed_s.removeprefix("seed"), str(N_MUT), str(CAP)))
                b = next(b for b in lin["breakthroughs"][1:] if 10 <= b["fitness"] < 50)
                if b["fitness"] != int(life_s):
                    bad.append(f"{pid}: breakthrough lifetime {b['fitness']} != {life_s}")
                    continue
                rule = b["genome"]
            out = pathlib.Path(tmp) / f"{pid}.png"
            info = json.loads(rust("plate", rule, str(CAP), str(out)))
            checked += 1
            mine = Image.open(out).convert("RGB")
            theirs = Image.open(STUDY / "plates" / f"{pid}.png").convert("RGB")
            meta_ok = all(info[k] == p[k] for k in ("rows_shown", "cols_shown", "live_cells"))
            if mine.size != theirs.size or mine.tobytes() != theirs.tobytes() or not meta_ok:
                bad.append(pid)
    record("E study plates (pixels identical)", checked, bad,
           f"512x512 RGB; not rebuilt: {skipped['scrambled']} scrambled, {skipped['class3']} class3 (NumPy RNG)")

    report["ok"] = not failures
    (HERE / "ports" / "crosscheck_report.json").write_text(json.dumps(report, indent=1) + "\n")
    print("\nALL CHECKS PASSED" if not failures else f"\nFAILED: {failures}")
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
