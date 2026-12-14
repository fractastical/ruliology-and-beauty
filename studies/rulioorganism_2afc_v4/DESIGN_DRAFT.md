# v4 design draft: evolution, curation and display (DRAFT, not filed, nothing spent)

Status 2026-12-13. To be turned into a plan filed publicly on AsPredicted before any data is
collected. Every number here is open to change until then.

## Why

v3 found a small preference for evolved forms (53.5%) shown as the first 300 rows in dark greys
at 2 px per cell. Two exploratory analyses since then (`studies/beauty_features/`,
`studies/wolfram_figures/`) suggest two things held it down:

* **Display.** In colour and over the whole life, the same organisms show branches, gaps and tiers
  that the grey 300-row crop hides.
* **Which forms.** Raters favoured wide forms with few holes and coarse, solid regions. The organism
  Wolfram features in his essay (decoded exactly from his figure) is extreme on exactly those
  properties: 92nd percentile for width, 4th for holes, 3rd for texture fineness among our 79 champions.

v4 separates three possible sources of appeal: evolution, curation and display.

## Stimuli

* **Rules.** The 79 champions; unselected rules from the 8M + 30M searches (442 that die after 300-1499
  steps). Every champion has a distinct unselected match within 15% of its lifetime. Matching is on
  lifetime first, then width and ink, by optimal assignment.
* **Curated champions.** The 20 champions with the highest score on a criterion fixed before any data:
  the v2+v3 feature model's prediction from width, holes, texture fineness, outline jaggedness and
  complexity (coefficients frozen in `studies/beauty_features/results.json`, commit 0769e93).
  Random champions are drawn from the other 59.
* **Two displays, the same for every rule type:**
  * G: as v3 (first 300 rows, 5 greys, 2 px per cell).
  * C: whole life, colours as in Wolfram's essay (white, purple, yellow, red, teal; index order fixed
    for all rules), scaled so that every plate has the same height; matched pairs have similar
    lifetimes, so cell sizes within a pair are similar.
  The colour order is assigned by colour index, identically for every rule. It is never tuned per rule.

## Design

Display is between raters (each rater sees only G or only C); everything else is within raters.
Each rater does 30 trials: 24 test, 2 retest, 2 catch, 2 practice.

| Test | Pair | Question |
|---|---|---|
| E (evolution) | random champion vs its lifetime-matched unselected rule | Does evolution add appeal at matched lifetime? |
| K (curation) | curated champion vs random champion | Does Wolfram-style picking add appeal among evolved forms? |
| D (display) | the E share in C minus in G | Does the display change how much evolution shows? |

8 E trials and 8 K trials per rater; the remaining 8 are curated champion vs unselected
(for the descriptive picture).

## Analysis (to be fixed in the filed plan)

* E and K: one-sample t-test on each rater's share, against 0.5, separately within each display;
  Holm across the four tests. Equivalence bounds 0.40-0.60.
* D: Welch t-test on rater shares, C vs G.
* Mixed logistic model, crossed rater and rule, as a robustness check.
* Exclusions as in v3 (catch, retest, speed, side).

## Sample and cost

* SD of rater shares in v3 was 0.15 at 10 trials; at 8 trials, about 0.17.
* To detect 0.55 with 80% power at Holm's strictest level (0.0125): about 130 raters per display.
* For D, detecting a 0.05 difference between displays needs about 180 per display. That is the
  costly part.

| Option | Raters | Pay ($1.00 each, about 4 min) | Prolific fee (about 33%) | Total |
|---|---|---|---|---|
| E and K only, adequately powered for each | 260 (130 per display) | $260 | $87 | **about $347** |
| Also power D | 380 (190 per display) | $380 | $126 | **about $506** |

The Prolific balance is $4.00, so a top-up is needed either way.
