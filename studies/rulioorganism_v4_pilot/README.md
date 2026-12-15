# v4 pilot: colour, whole-life display (EXPLORATORY; run 2026-12-13, 40 raters, see LAUNCH.md and data/)

A small exploratory batch, originally planned to size a registered v4 study (`studies/rulioorganism_2afc_v4/DESIGN_DRAFT.md`), which was not run.
Its only job is to tell us roughly how large the effects are in the new display, so the registered
study can be sized and focused. It will be reported as exploratory and kept separate from the
registered study; raters who take it will be excluded from the registered study.

## Stimuli (`scripts/rulioorganism_v4_pilot_stimuli.py`)

* Whole life, colours as in Wolfram's essay (fixed colour per index for every rule), each organism
  scaled to fill a 400 x 900 px plate (0.58-2.99 px per cell, median 0.92).
* 20 **curated** champions: highest z(width) - z(holes) - z(texture fineness) on the v3 plates.
  59 **random** champions: the rest.
* Each random champion is matched to an unselected rule (8M + 30M searches) on lifetime first, then
  width and ink: standardised differences 0.09 (lifetime), 0.00 (width), -0.02 (ink); lifetimes within
  17% in every pair (`stimuli/balance.json`).

## Trials (`scripts/rulioorganism_v4_pilot_trials.py`)

4 lists x 24 trials, about 3-4 minutes: 10 evolution (random champion vs matched unselected), 10 curation
(curated vs random champion), 2 retests, 2 catch. Sides balanced 5/5 per block.

## Plan

* 40 raters, 10 per list, $0.80 each (about $16/h), desktop, same filters and exclusions as v3, and
  excluding everyone who took v2 or v3 or the pilots.
* Cost: about $32 pay + about $11 Prolific fee = **about $43**.
* Report: each rater's share choosing the champion (evolution) and the curated champion (curation),
  mean and 95% CI, with the same exclusions as v3. No significance claims.
* Decision rule written down now: if the evolution share is 0.56 or more, the registered study keeps the
  evolution test as primary; if it is below 0.53, the registered study makes curation and display primary.
