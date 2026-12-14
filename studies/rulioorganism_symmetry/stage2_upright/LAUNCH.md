# Symmetry check, stage 2 (upright asymmetric), launch record (2026-12-14)

Written before any stage 2 data. Design and analysis: ../PREREGISTRATION.md, Amendment 2 (4c0f5a8).

| List | Prolific study | Task Builder batch | Dataset sha256 |
|---|---|---|---|
| 0 | 6b1f31485441e186f8ef1cbd | 01a271d5-7c1f-733c-88a3-1e68fca35966 | 3c17b96f60526488e66e697a163df0c5e90ec3a68a7e9eac804ab9fc9548f65b |
| 1 | 6b1f322ed92681f497271253 | 01a271d9-57c1-72bb-82f0-dfc524e1735f | 1e35990127dcb80f3728d3d3769f2cba57eb5ff647061992f101c1765a225736 |

Plate set sha256: 1481135612db624ff83208204ec054dfc1d9fbf0898db65964044d8e5da5dd79

Settings (both): 10 participants, 24 tasks per participant, 3 min, $0.80 reward, desktop only,
label Decision making, content warning none. Filters: approval rate 95-100, vision yes, fluent
English, exclude all 12 earlier studies (incl. symmetry stage 1) and the other stage 2 list.
Cost $10.67 per list ($8.00 + $2.67 fee), $21.34 total.
Analysis: uv run scripts/rulioorganism_symmetry_analysis.py studies/rulioorganism_symmetry/stage2_upright/private --out studies/rulioorganism_symmetry/stage2_upright/data --trials studies/rulioorganism_symmetry/stage2_upright/trials
