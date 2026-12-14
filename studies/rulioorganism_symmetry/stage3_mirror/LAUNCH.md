# Symmetry check, stage 3 (same organism with/without symmetry), launch record (2026-12-14)

Written before any stage 3 data. Design and analysis: ../PREREGISTRATION.md, Amendment 3 (1dbaa54).

| List | Prolific study | Task Builder batch | Dataset sha256 |
|---|---|---|---|
| 0 | 6b20162652175e0610b85afe | 01a2754f-9c10-702e-99df-46ad39c12708 | 7654c415ef32b857... (trials/lists_summary.json) |
| 1 | 6b20178efb2cb902e5a61dd9 | 01a27557-70c3-734f-a037-1f87e1d767cb | db7fa22f8b9c8186... (trials/lists_summary.json) |

Settings (both): 10 participants, 24 tasks per participant, 3 min, $0.80 reward, desktop only,
label Decision making, content warning none. Filters: approval rate 95-100, vision yes, fluent
English, exclude all earlier studies (14 for list 0; 15 for list 1, including list 0).
List 1 was published first; list 0 was then edited to exclude list 1 (15 studies) and published.
Cost $10.67 per list ($8.00 + $2.67 fee), $21.34 total.
Deployed images to be checked against the committed datasets with scripts/verify_deployed_datasets.py.
Analysis: uv run scripts/rulioorganism_symmetry_analysis.py studies/rulioorganism_symmetry/stage3_mirror/private --out studies/rulioorganism_symmetry/stage3_mirror/data --trials studies/rulioorganism_symmetry/stage3_mirror/trials
then uv run scripts/rulioorganism_mirror_secondary.py
