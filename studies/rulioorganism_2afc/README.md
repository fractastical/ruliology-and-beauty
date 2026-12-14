# Rulioorganism 2AFC beauty: Prolific soft launch (brief step 5)

Built 2026-12-07 from `rulioorganism_aesthetics_prolific_brief.md`. Status: **run on 7 December 2026** (results below; the launch notes are kept as written).

- Prolific project "Rulioorganism aesthetics (viable-persistence 2AFC)", study
  "Which abstract pattern is more beautiful? (~12 min)", Task Builder batch
  "Rulioorganism 2AFC beauty soft-launch (100 plates, 90 trials)".
- 10 participants, desktop only, 12 min, $3.00 each ($15/hr, about £12/hr), total $40.00 with fees.
- Filters: approval rate 95-100%, normal or corrected vision, fluent English.
- Stimuli: `scripts/rulioorganism_aesthetics_prolific_stimuli.py`. Hashes are in `STIMULUS_HASH.txt`,
  each plate's source is in `plates_manifest.json`, and the left/right order of every trial is in `trial_key.csv`.

## Ways this departs from the brief, to settle before the full launch
1. Beauty block only, monochrome arm only. There is no lifelikeness block and no palette or rotation arm.
2. All 10 participants see one shared set of 90 trials (80 pairs, 8 flipped retests, 2 catch).
   The brief calls for a sparse design with different pairs per participant. A per-participant set
   came to about 25 MB, too big to upload. Every plate appears in at least one pair.
3. Catch trials pair a blank plate with a structured one. The expected answer is the structured side.
   There is no "pick left" catch trial, because Task Builder can't vary the instructions per trial.
4. The task is built in Prolific Task Builder, not jsPsych, Gorilla or Qualtrics. Answers come from a
   Left/Right dropdown. Reaction times are not recorded at the trial level, so the brief's
   too-fast rule (median RT under 200 ms) can't be applied.
5. Every plate is scaled to fit a 512 px canvas. The short-lived plates (about 14x9 cells) therefore show
   visibly larger cells than the others, which could give away their regime.
6. Not done yet: no prereg on OSF or AsPredicted, no ethics exemption, no blocklist for later pilots.
   The brief requires the prereg and ethics steps before a paid launch.
7. Not applied: the brief's ">= 50 prior submissions" filter. I couldn't find Prolific's
   total-submissions filter.

## Soft-launch data (n = 10, collected 2026-12-07)

Published 2026-12-07 11:09; all 10 submissions completed by ~11:25. No country filter was applied
and the study was not pre-registered, so this is pilot data, not confirmatory.

Rebuild from a Prolific export (unzipped `batch-export-*` folder):

    python scripts/rulioorganism_2afc_ingest.py <export_dir>

`data/` (committed, pseudonymized):

| file | contents |
|---|---|
| `responses.csv` | 900 rows: participant × trial, sides, regimes, choice, catch scoring, retest link |
| `participants.csv` | catch accuracy, retest consistency, left bias, timing from Prolific per-task timestamps |
| `pairwise_regime.csv` | regime × regime win counts (first showings only, included participants; rebuilt with `rulioorganism_2afc_ingest.py --tables-only`) |
| `regime_summary.csv` | win rate and Bradley–Terry strength per regime (first showings only) |
| `batch.json` | Prolific batch metadata |

Participant IDs are salted SHA-256 pseudonyms. The salt and the Prolific-ID map live in `private/`
(git-ignored). The raw export (31 MB, mostly embedded images) is not committed.

Exclusions follow the brief: catch accuracy < 100 % or retest agreement < 0.5. All 10 pass.
`retest_ge_75pct` is a stricter sensitivity flag (8/10 pass). Timing is the gap between
consecutive Prolific task timestamps, not a stimulus-locked RT; the brief's 200 ms rule
can't be applied.

First look (all 10, 880 non-catch trials; descriptive only):

| regime | win rate | BT strength |
|---|---|---|
| scrambled | 0.748 | 3.97 |
| sym_long | 0.748 | 3.45 |
| class3 | 0.573 | 1.29 |
| asym_long | 0.273 | 0.35 |
| short_lived | 0.154 | 0.16 |

Head to head, sym_long vs scrambled is 40–40. Symmetry and density appear to drive
preference, with no detectable viable-persistence advantage over the within-silhouette scramble
at this n. short_lived is probably penalized by its visible pixelation (deviation 5).
