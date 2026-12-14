# Rulioorganism 2AFC beauty: v2 stimuli (matched-pair design)

This is the redesign after the n = 10 soft launch (`../rulioorganism_2afc/`). Rebuild it with:

    uv run --with numpy --with scipy --with pillow --with matplotlib --with psutil \
      --with pandas --with networkx --with scikit-learn \
      python scripts/rulioorganism_aesthetics_prolific_stimuli_v2.py
    uv run --with numpy --with scipy python scripts/rulioorganism_2afc_power.py

## Changes from v1

1. **A structure-destroying scramble.** v1 used the paper's micro-scramble
   (`scramble_within_silhouette`). It shuffles grey levels among live cells but keeps every hole
   and branch, so it tests fine texture only. The pilot tied 40–40 against it, which the paper
   reads as "texture doesn't matter". v2 instead shuffles every cell between the outer edges of
   each row, end cells included. Per-row cell counts are kept; the outline only approximately
   (150-374 rows per pair have a moved edge, up to 60 px). Symmetry and branching are destroyed and
   enclosed holes are reduced, not removed (all 40 scrambles keep some). It is a bundled
   disruption, so it cannot say which feature carries a preference.
2. **Matched pairs.** Each of 40 champions is shown against its own scramble, as the
   primary test.
3. **One cell = one pixel for every plate.** This removes v1's "blocky" short-lived
   plates. Short-lived organisms are now shown at their true, tiny size, so that regime is
   exploratory only.
4. **Balanced cross-regime block** with 32 trials, plus 6 retests and 2 catch trials, for 80
   trials in total (about 10 min).

## Files

| file | contents |
|---|---|
| `plates/` | the 140 plate PNGs |
| `plates_manifest.json` | regime, source seed, rows and columns shown, live-cell count, and SHA-256 for each plate |
| `taskbuilder_dataset.json` | the upload file for Prolific Task Builder (80 rows, about 3.2 MB) |
| `trial_key.csv` | the left and right plate and the trial kind for every trial |
| `STIMULUS_HASH.txt` | hashes to cite in the pre-registration |
| `power_simulation.csv` | the power simulation results |
| `PREREGISTRATION.md` | the pre-registration draft (not filed) |

## Check run (n = 10, collected 2026-12-10)

Published 15:55; all 10 completed (median 7:44, against the 10 min that was priced). The filters
were UK/US, approval rate ≥ 95 %, normal or corrected vision, fluent English, no v1 participants,
and desktop only. Per PREREGISTRATION.md, these data are **not** part of the confirmatory sample.

    python scripts/rulioorganism_2afc_ingest.py <export_dir> --study rulioorganism_2afc_v2
    uv run --with numpy --with scipy python scripts/rulioorganism_2afc_v2_analysis.py

QC: 10/10 passed catch (2/2), retest (≥ 3/6), speed (median gap ≥ 1.5 s), and side-bias rules.
Mean retest agreement was 0.83.

Results (`data/h_tests.json`; descriptive, first showings only, retests used only for the
reliability check; these match the paper and `data/rulioorganism_reanalysis.json`):
- **Champion vs its own row-span scramble:** the champion was chosen on 313 of 400 matched
  trials. Participant mean 0.78 (bootstrap 95 % CI 0.57–0.94); by participant t(9) = 2.83,
  p = .020; Wilcoxon p = .014; sign test 8 vs 2, p = .11. All 40 champions were
  chosen more often than not (descriptive; no organism-level test, since every rater saw every organism).
- **Individual differences:** 8 of 10 participants chose the champion on 77.5–100 % of trials, but
  2 mostly chose the scramble (15 % and 25 %).
- **Cross block (4 trials per pairing per person, descriptive):** champion vs class3 30–10;
  champion vs asym_long 38–2. Bradley–Terry log differences +1.42 [0.51, 2.97] and
  +3.13 [1.60, 5.95] come from a 10-person bootstrap and are not tests.
- **Class III plates here** were screened only for survival to row 500, width ≥ 80 and damage
  spread ≥ 0.35 (not the paper's K/n and entropy screens), and 19 of 20 were cropped to the central
  480 columns (symmetric up to one edge column).
- **Legibility:** the plates were legible, and no one failed a catch trial.
