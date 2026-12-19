# Symmetry check: preregistration (written 2026-12-13, before any data)

Committed and pushed to this repository before the Prolific studies were published; the commit
timestamp is the registration time. Not filed with an external registry.

## Question and hypothesis

Earlier studies suggested that mirror symmetry is the only trait that reliably drives which
rulioorganism people find more beautiful (v2: 63% chose the more symmetric form; exploratory,
one study). This study tests that directly.

**H1.** With evolution, lifetime, width and ink held fixed, raters choose the mirror-symmetric
organism more often than the asymmetric one: mean per-rater share choosing symmetric > 0.5.

## Stimuli (`scripts/rulioorganism_symmetry_stimuli.py`; `stimuli/balance.json`)

* Symmetric: the 79 evolved champions (symmetric rules, as in Wolfram's setup).
* Asymmetric: champions evolved by the identical procedure with symmetry switched off
  (3000 lineages; 1688 live 300-1500 steps).
* 40 pairs, matched 1:1 on lifetime, width and ink. Standardised differences (asymmetric minus
  symmetric): lifetime 0.04, width -0.20, ink -0.08; lifetimes within 15% in every pair.
* Real asymmetric organisms are not just unmirrored: many lean or drift sideways. The contrast is
  "symmetric vs asymmetric evolved organisms", not a pure mirror manipulation.
* Display identical to the v4 pilot: colour, whole life, scaled into a 400 x 900 px panel.

## Procedure

4 Prolific Task Builder lists of 24 trials: 20 symmetry pairs (symmetric side 10 left / 10 right),
2 retests (sides swapped), 2 catch trials (blank vs pattern). Each pair appears in two lists on
opposite sides. 10 raters per list (40 total), $0.80, desktop, approval 95-100%, normal/corrected
vision, fluent English; everyone from earlier studies and the other lists excluded.
Question: "Which pattern do you find more beautiful?"

## Exclusions (same as v3 and the v4 pilot)

A rater is excluded if any of: a catch trial wrong; both retests inconsistent; median time between
answers < 1.0 s; > 90% of test answers on one side. Excluded raters are paid and not replaced.

## Analysis (`scripts/rulioorganism_symmetry_analysis.py`)

* Primary: per-rater share choosing the symmetric organism over the 20 symmetry trials; one-sample
  two-sided t-test against 0.5, alpha = 0.05; report mean, 95% CI, dz.
* Interpretation: H1 supported if p < 0.05 and mean > 0.5. If p >= 0.05 and the 95% CI lies within
  0.40-0.60, report "no preference as large as 60/40 in this display". Otherwise inconclusive.
* Robustness (reported, not used for the decision): Wilcoxon and sign tests; all raters without
  exclusions; per list; per pair share across raters.
* Power: 36-40 raters. If the true share is 0.60 or more (v2 gave 0.63) with per-rater SD about 0.17,
  power is above 0.95; at 0.55 it is about 0.45.

## Amendment 1 (2026-12-14, before any data): staged collection

* Verified before launch, at no cost: all 4 datasets decode to the trial keys; 20 symmetric-vs-
  asymmetric pairs per list, symmetric side 10/10; retests and catch trials correct; lists 0/2 and
  1/3 show the same pairs on opposite sides. The analysis script was run end to end on simulated
  exports (true share 0.65 -> estimate 0.63, "H1 supported"; true share 0.50 -> 0.46, "no preference
  as large as 60/40"; planted catch failures excluded).
* Stage 1: list 0 only, 10 raters (about $10.66). Checks that data arrive in the expected format,
  timing is reasonable and exclusions are rare.
* Continue to lists 1-3 unless (a) the setup fails, or (b) the stage-1 mean share choosing
  symmetric is below 0.50 (futility). The decision never depends on the result being significant,
  and stopping only for futility cannot raise the false-positive rate.
* The confirmatory test uses all raters from all stages together, as specified above.

## Amendment 2 (2026-12-14, after stage 1, before any stage 2 data): upright asymmetric forms

Stage 1 (list 0, 8 included raters) gave a share of 0.92 choosing symmetric; the stage-1 stop rule
says continue. Because many asymmetric organisms lean sideways, stage 2 replaces lists 1-3 with a
test that separates mirror symmetry from leaning. Lists 1-3 of the original design are not run.

* Stimuli (`scripts/rulioorganism_symmetry_upright_stimuli.py`, `stage2_upright/stimuli/`): only
  asymmetric organisms whose row centre drifts sideways by less than 0.5 of their mean row width over
  the whole life (156 of 1688; median drift of those used 0.28 widths), matched 1:1 to symmetric
  champions (weights 3/8/3 on log lifetime, log width, ink). 40 pairs. Standardised differences
  (asymmetric minus symmetric): lifetime 0.13, width -0.38, ink -0.31. Upright asymmetric organisms
  are narrower than symmetric ones and this could not be matched away; see the width check below.
* Procedure: 2 lists x 24 trials (20 symmetry pairs, symmetric side 10/10, 2 retests, 2 catch), 10
  raters per list, all other settings and exclusions as above; everyone from stage 1 and earlier
  studies excluded. Verified before launch as in Amendment 1 (fake share 0.70 -> estimate 0.76).
* Primary (stage 2): per-rater share choosing symmetric over upright asymmetric, one-sample two-sided
  t-test against 0.5, alpha 0.05, same verdict rules as above.
* Reported alongside (not confirmatory): stage 1 and stage 2 pooled; stage 2 minus stage 1 mean
  (Welch t). If stage 2 is clearly lower than stage 1 (e.g. below 0.75), leaning contributed to the
  stage-1 effect; if similar, mirror symmetry itself drives the preference.
* Width check (exploratory): Spearman correlation across the 40 pairs between the share choosing
  symmetric and log(width asymmetric / width symmetric); also against each pair's drift.

## Amendment 3 (2026-12-14, before any stage 3 data): the same organism with and without symmetry

Reviewers of the paper draft pointed out that stages 1-2 compare *different* organisms, so they show a
preference for these symmetric champions over these asymmetric organisms, not that symmetry itself causes
it. Stage 3 manipulates symmetry within one organism. Stages 1-2 are unchanged and reported as they are.

* Stimuli (`scripts/rulioorganism_mirror_stimuli.py`, `stage3_mirror/stimuli/`), two directions so that
  editing an image cannot by itself favour the symmetric side:
  - make-symmetric (20 pairs): an upright asymmetric evolved organism (from the stage-2 pool) against a
    copy with one half mirrored onto the other about the median row centre. Only organisms whose mirrored
    copy loses no row and keeps 0.8-1.25 of the ink were eligible (59 of the pool); 20 drawn at random.
  - break-symmetry (20 pairs): a symmetric champion (20 of the 40 used in stage 2, drawn at random) against
    a copy with every cell right of the centre column moved down by max(5, 8% of lifetime) rows (ink identical).
  Within each pair the organism, its cells and colours are the same; height, width and ink count are equal
  or nearly so (balance.json).
* Procedure: 2 lists x 24 trials (10 + 10 pairs per list, symmetric side 10/10, 2 retests, 2 catch),
  10 raters per list, everything else as above; everyone from all earlier studies excluded.
* Primary (stage 3): per-rater share of the 20 first-showing trials on which the symmetric version was
  chosen; one-sample two-sided t-test against 0.5, alpha 0.05; verdicts as above.
* Secondary (reported, not confirmatory): the share in each direction separately; and an editing-bias
  estimate, the mean of (make-symmetric share) and (1 - break-symmetry share), i.e. how often the edited
  image was chosen. If symmetry drives choice, both direction shares exceed 0.5 and the editing-bias
  estimate is near 0.5.
* Exclusions: as above (catch, both retests inconsistent, median gap < 1 s, > 90% one side).

## Note added 2026-12-19, after all data: Amendment 3's stimulus description

Amendment 3 says that within each pair "the organism, its cells and colours are the same; height, width and ink
count are equal or nearly so". That describes the intent, not the plates shown. Mirroring one half changes the
grid's width and shape; shifting one half leaves a seam and changes height and display scale; the symmetric
version was denser on average in both directions (see `stage3_mirror/stimuli/balance.json` and the paper).
Amendment 2's reading that stages 1-2 test "symmetry itself" is likewise not licensed: those stages compare
different organisms. The amendments are left as written; this note records the correction.
