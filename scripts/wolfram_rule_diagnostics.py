#!/usr/bin/env python3
"""Checks on the decoded Wolfram rule table that need no copyrighted image:
coverage, conflicts, reflection symmetry and quiescence. Writes them into
studies/wolfram_figures/wolfram_basic_setup_rule.json under "diagnostics"."""
import json, itertools, pathlib
p = pathlib.Path(__file__).resolve().parent.parent / "studies/wolfram_figures/wolfram_basic_setup_rule.json"
d = json.loads(p.read_text())
rows = d["table"]
m, conflicts = {}, 0
for a, b, c, out in rows:
    if (a, b, c) in m and m[(a, b, c)] != out:
        conflicts += 1
    m[(a, b, c)] = out
cells = sorted({x for r in rows for x in r[:3]})
full = all(k in m for k in itertools.product(cells, repeat=3))
asym = [k for k in m if (k[2], k[1], k[0]) in m and m[k] != m[(k[2], k[1], k[0])]]
blank = min(cells)
d["diagnostics"] = {
    "script": "scripts/wolfram_rule_diagnostics.py",
    "entries": len(rows), "distinct_neighbourhoods": len(m), "colours": cells,
    "complete": full, "conflicting_entries": conflicts,
    "reflection_violations": len(asym),
    "quiescent": m.get((blank, blank, blank)) == blank,
    "note": "Checks internal consistency only; agreement with the essay's figure is not measured here.",
}
p.write_text(json.dumps(d, indent=1) + "\n")
print(json.dumps(d["diagnostics"], indent=1))
