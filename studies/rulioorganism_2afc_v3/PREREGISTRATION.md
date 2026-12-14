# Preregistration draft: does evolution add anything beyond what long-lived rules look like? (v3, part 1)

Status: **draft, not filed** (12 December 2026). File on OSF or AsPredicted before any data are
collected. Nothing in this study has been shown to anyone.

## 1. Background

In two exploratory pilots (n = 10 each; paper "Ruliology and Beauty") raters preferred evolved
symmetric cellular-automaton patterns ("champions") to asymmetric and row-shuffled ones, but no
comparison isolated evolution or lifetime. A search of 8 million random symmetric rules found 94 that
die between 300 and 1,500 steps without any evolution ("unselected"); on the displayed window they
match the champions closely in width, ink, row-gap fraction and holes
(`stimuli_draft/balance.json`, all standardised differences below 0.07).

## 2. Hypotheses

- **H1 (primary).** Raters choose the champion over its matched unselected pattern more often than not.
  The conjecture that selection for lifetime adds visible beauty predicts a share above 0.5; a share
  near 0.5 would suggest that champions look the way long-lived rules look, however they are found.
- **H2 (secondary).** Raters choose the champion over its own symmetric scramble (same outline,
  symmetry and row colours; branching and row alignment destroyed) more often than not.

## 3. Stimuli (locked by hash before filing)

- Plates: `stimuli_draft/plates/` from `scripts/rulioorganism_v3_stimuli.py`, plate-set SHA-256 in
  `stimuli_draft/balance.json`. Every plate shows the first 300 rows (no endings visible), 2 px per cell,
  five greys, 640 px canvas.
- Trial lists: 4 lists from `scripts/rulioorganism_v3_trials.py` (seed 20261213, 10 per block, 2 retests).
  Each list: 10 primary pairs (10 champions), 10 secondary pairs (10 other champions), 2 retests (one of
  each, sides swapped), 2 catch trials; 24 trials, about 3 minutes. Sides balanced 5/5 within each block;
  order shuffled per list. The 4 lists together use all 79 champions. Raters are spread evenly over lists.
- Question on every screen: "Which image is more visually beautiful?"

## 4. Participants and stopping rule

- Prolific, adults, desktop, fluent English, approval >= 95%; pilot raters excluded.
- Recruit **115** (29, 29, 29 and 28 per list; set by the available budget); analyse everyone who passes the exclusions below. No interim looks and
  no top-up.
- Power: about 0.9 to detect a population mean share of 0.60 for H1 at alpha .05 under rater
  heterogeneity of 1.5-3.5 logits (`design/power_grid.json`; rechecked for 10 primary trials and a pool
  of 79 pairs: 0.87-0.98 at N = 150, 0.99-1.00 at N = 280; at N = 115 roughly 0.75-0.93; a 55% share would usually be missed); a true share of 0.55 would usually be missed.

## 5. Exclusions (fixed before data collection)

1. Either catch trial failed.
2. Both retests answered inconsistently.
3. Median time between answers under 1.0 s.
4. The same side chosen on more than 90% of the 20 primary and secondary trials.
Every exclusion is reported with counts; a sensitivity analysis includes everyone who finished.

## 6. Analysis

- **Unit:** the rater. Only first showings count; retests are for exclusion only.
- **H1 primary test:** one-sample t-test of rater shares (champion chosen / 10 primary trials) against
  0.5, two-sided. Report the mean share with a 95% CI and the share of raters above and below 0.5.
- **H2:** the same test on the 10 secondary trials.
- **Multiplicity:** Holm over H1 and H2.
- **Robustness (pre-specified, not confirmatory):** (a) Wilcoxon signed-rank and sign tests on the same
  shares; (b) logistic mixed model with crossed random intercepts for rater and champion; (c) mean share
  by list; (d) whether the H1 effect depends on match distance (`pairs.csv`).
- **Interpreting a null:** the smallest effect of interest is a share of 0.60 (or 0.40). If the 95% CI
  for the H1 share lies within 0.40-0.60, we will report that evolution adds no preference of that size
  beyond what long-lived rules look like, at this display. With 150 raters the CI half-width is expected
  to be about 0.05-0.06, so the study cannot rule out smaller effects (e.g. 0.55); we will say so.

## 7. What this study cannot show

Endings are not visible, so it says nothing about whether finite life itself matters (part 2, separate
study). Champions live longer than their unselected matches (median 976 vs 464.5 steps); lifetime is not
displayed, but the patterns may differ below row 300 in ways raters never see.

## 8. Ethics

No ethics committee or IRB determination was sought (researcher's decision). Participants give informed
consent on a first screen and can withdraw; only pseudonymised data are published. See `ETHICS.md`.
