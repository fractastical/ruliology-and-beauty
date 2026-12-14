# "Which looks more alive?" study: plan (written 2026-12-15, before any data)

Status: plan only. Nothing set up on Prolific. Launch needs a Prolific top-up and the author's go.

## Question
The essay remarks that rulioorganisms look strikingly biological and expects life elsewhere to share their
visual signatures. Our studies asked about beauty only. This study asks: do raters judge evolved
organisms as more like living things than unselected rules of the same lifetime, width and ink?

## Design
- Stimuli and trial lists: exactly the colour pilot's (studies/rulioorganism_v4_pilot/trials/list_00..03,
  dataset hashes in that study's LAUNCH.md; regenerate with scripts/rulioorganism_v4_pilot_trials.py,
  seed 20261214). Same images, pairs, sides, catch and repeat trials. Only the question changes.
- Question on every trial: "Which of these looks more like a living organism?" (left / right).
  Instructions say these are computer-generated patterns and there is no right answer.
- 4 lists x 10 raters, $0.80 each, same filters as the pilot. Excluded: everyone who took any earlier
  study in this project (all 17 Prolific studies), and the other lists.

## Analysis (scripts/rulioorganism_v4_pilot_analysis.py logic, with the question relabelled)
- Exclusions as in the colour pilot: failed catch trial, inconsistent repeats, median RT < 700 ms.
- Primary (A1): per rater, share of first-showing evolution trials choosing the champion; one-sample
  t-test against 0.5; 95% CI. Interpreted against the 0.40-0.60 band used before.
- Secondary (A2): same for curated vs random champions.
- Secondary (A3): plate-level association between "alive" win share here and "beautiful" win share in
  the colour pilot (Spearman, same plates), to ask whether the two judgments track each other.
- Exploratory: the essay-measures (visual impact, boundary dimension, heteroplexy proxy) and earlier
  traits as predictors of "alive" choices, as in scripts/rulioorganism_essay_measures.py.

## Power
40 raters, 10 evolution trials each: detects a share of about 0.58 or more with 80% power (SD 0.17);
smaller effects would be reported as not detected, with CIs.
