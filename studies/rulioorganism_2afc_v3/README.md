# Rulioorganism 2AFC v3: design work for a matched study (no data collected)

Status, 12 December 2026: design only. No preregistration filed, nothing launched. No ethics determination will be sought (researcher's decision); participants give informed consent on a first screen.

## Question

Does blind selection for long finite life produce forms people find more beautiful, once the
comparison images are matched? Two parts:

1. Does evolution add anything beyond lifetime? Champions against **unselected** symmetric rules
   with a similar finite lifetime, found by random search, matched on shape.
2. Does finite life matter? Long-lived rules (evolved or not) against symmetric rules that never end,
   matched on size and ink.

## Step 1: unselected long-lived rules (`scripts/rulioorganism_v3_search.py`)

Random symmetric k=5, r=1 rules (half fully random, half with 30-90% of entries set to blank),
seeds 10,200,000 to 18,199,999. 8,000,000 rules gave **94** that die with 300 <= L < 1500
(about 1 in 85,000). Every hit is stored with its seed and genome in `design/unselected_long_lived.jsonl`.
A first 200,000-rule run (seeds 10,000,000+) found 3, at the same rate.

They look like the evolved champions: narrow (median width 87 vs 103), symmetric, branching, with
similar ink and row-gap fraction. See `design/pairs.png` (left of each pair: champion; right: unselected).

## Step 2: matching (`scripts/rulioorganism_v3_match.py`)

Optimal one-to-one assignment of the 79 symmetric champions to the 94 unselected rules on
log lifetime, log width, ink fraction and row-gap fraction (standardised). Standardised mean differences:

| pairs | log L | log width | ink | row gap |
|---|---|---|---|---|
| all 79 | 0.84 | 0.19 | 0.01 | 0.04 |
| best 60 | 0.59 | 0.17 | -0.03 | 0.06 |
| best 40 | 0.36 | 0.15 | 0.05 | -0.02 |

Shape, ink and gaps match well. **Lifetime does not**: champions median 976 rows, unselected 464.5.
Evolution reaches longer lives than random search finds at this effort. Options: search further for
long unselected rules (24 of the 94 exceed 800 rows, about 1 in 330,000 rules), restrict to champions under about
1,000 rows, or show both images cropped to a common height (then the ending is not visible, which is
fine for part 1 but not for part 2).

## Step 3: power (`scripts/rulioorganism_v3_power.py`, `scripts/rulioorganism_v3_pilot_variance.py`)

Pilot rater heterogeneity on the logit scale is large: about 2.4 (v2 matched contrast) to 3.5 (v1
champion vs Class III); estimates from 10 raters are unstable. Simulated design: each rater sees a fresh
random draw of m primary pairs from a pool of 100; test = one-sample t-test on rater shares, two-sided .05.
1,000 simulations per cell (`design/power_grid.json`).

| true mean share | rater SD 1.5 | 2.5 | 3.5 |
|---|---|---|---|
| 0.55, N=150 | 0.58 | 0.41 | 0.36 |
| 0.55, N=300 | 0.87 | 0.70 | 0.61 |
| 0.60, N=100 | 0.94 | 0.82 | 0.74 |
| 0.60, N=150 | 0.99 | 0.95 | 0.89 |
| 0.65, N=100 | 1.00 | 0.99 | 0.97 |

(pattern SD 0.4, m=20.) Trials per rater barely matter (m=40 gives the same power): rater
heterogeneity dominates. With a large pattern SD (0.8) and a fixed pool of 100 pairs, the rater-level
t-test's false-positive rate rises to as much as 0.15 at N=300, so the confirmatory analysis should model
patterns as well (crossed rater x pattern), or use a larger pool.

Planning figure: **about 150 analysed raters** detects a 60% mean preference with power about 0.9 under
all heterogeneity values tried. A 55% preference would need well over 300.

## Step 4: draft stimulus pool for part 1 (`scripts/rulioorganism_v3_stimuli.py`)

Every plate shows the first 300 rows (2 px per cell, at most the central 301 cells, the v2 greys, 640 px
canvas), so no type shows an ending and lifetime is not visible. 294 plates in `stimuli_draft/plates/`;
`manifest.csv` (genome, source seed, lifetime, displayed features), `pairs.csv`, `balance.json`,
`preview.png` (columns: champion, unselected, symmetric scramble, asymmetric).

Balance on the displayed window (standardised mean differences, all 79 pairs):

| contrast | log width | ink | row gap | holes | lifetime (not shown) |
|---|---|---|---|---|---|
| champion vs unselected | -0.01 | -0.02 | 0.07 | 0.06 | 0.97 |
| champion vs symmetric scramble | 0 | 0 | 0 | 0.08 | same pattern |
| champion vs asymmetric (57) | 0.27 | **1.19** | 0.50 | 0.50 | 0.16 |

The symmetric scramble shuffles the cells strictly inside each row's left half-span and mirrors them:
it keeps symmetry, the outline (row ends) and each row's colours exactly, and removes branching and
alignment between rows. The unselected control is well matched. **The asymmetric control is not**:
asymmetric champions are much sparser; it needs a larger pool (more evolved seeds) before use.

## Not done yet

Larger asymmetric pool; lifetime-matched pairs with visible endings and never-ending matched controls
for part 2 (a 30-million-rule search for long-lived unselected rules is running); trial lists with a
fresh random draw per rater (done, step 5); preregistration filing.

## Step 5: launch package for part 1 (drafts; nothing launched)

- `ETHICS.md`: study summary for a reviewer, consent and information screen, data handling (incl. GDPR),
  the decision not to seek a determination, pre-launch checklist.
- `PREREGISTRATION.md`: H1 champion vs unselected (primary), H2 champion vs symmetric scramble; 165
  recruited, at least 150 analysed; exclusions; rater-level tests with Holm; robustness analyses.
- `trials/list_XX/trial_key.csv` (4 lists x 24 trials, about 3 minutes; US$0.80 each; 115 raters, about US$123, set by the available balance) from `scripts/rulioorganism_v3_trials.py`;
  the Task Builder datasets (`taskbuilder_dataset.json`, about 1.1 MB each) are rebuilt by the script and
  not committed.
