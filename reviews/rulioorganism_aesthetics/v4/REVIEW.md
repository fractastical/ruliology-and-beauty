# Adversarial review v4 — rulioorganism_aesthetics (commit 7fdc181)

All three reviewers completed, blind to each other. Scores are elicited opinions.

| Reviewer | Score | Verdict | results-traceable | right-to-publish |
|---|---|---|---|---|
| GPT-6.2 Sol (gpt.json) | 5/10 | do-not-post | fail | unknown |
| Grok 4.7 (grok.json) | 6/10 | post-after-fixes | pass | fail |
| Muse Wonder 1.0 (muse.json) | 4/10 | post-after-fixes | fail | unknown |

v3 findings (1-4, minor 5-8): all three close 1, 2, 3, 5, 6; 4 (ethics) open; 8 (public reproducibility) partly closed;
7 (win_interior) closed by GPT and Muse, partly by Grok.

## Findings (merged, most severe first)
1. **Ethics/consent** (all three; GPT fatal). No ethics, consent or exemption statement; v1 README says "no ethics
   exemption" and the v2 preregistration lists consent text as a placeholder. Author has chosen not to address.
2. **Seed description wrong** (all three). tex:212-213 says the three asymmetric arms use different seeds. The 2,000-
   and 3,351-mutation arms share seeds s+100000 (the longer one continues the same lineages: 34 rise, 66 tie, 0 fall);
   only random grouping (s+200000) differs. Fix the sentence; consider a paired comparison.
3. **Abstract 40-40 clause** (GPT, Muse). "copies with the same outline and shuffled grey shades" fits only 1 of 8
   pairs (4-6); the other 7 compare different champions' outlines. Body is right; abstract overgeneralises, and
   "fine shading matters little" is not supported.
4. **Extinction lemma needs quiescence** (Muse). tex:78/82 say extinction holds for any rule; `win_void`/`step_void`
   take `hq : f.Quiescent`. Say "any quiescent rule".
5. **Reproducibility** (GPT, Muse). Repository not public; sweep imports an external metrics package by absolute
   path; scrambled_sym Delta_K_struct is hard-set to 0.0 in the pilot JSON; reanalysis does not emit every prose
   number (pooled test, full QC) and still emits an old six-contrast Holm family.
6. **"h_tests.json agrees"** (all three). Counts and tests agree, but its CI is 57.3-94.2% vs paper 57-95% and its
   BT contrast is a different estimand. Say exactly what agrees.
7. **Symmetry rho=0.52 is silhouette symmetry** (Muse). Computed on binary occupancy with axis registration, not the
   displayed greyscale. Relabel or recompute.
8. **Fixed-stimulus estimand** (GPT). Every rater saw one fixed pair set; tests generalise over raters, not images.
   State this with each headline test; report per-image heterogeneity.
9. **Theory/H1** (GPT, Muse). No contrast isolates finite vs indefinite life; plates rarely show a pattern ending.
   Mostly conceded; keep the conjecture labelled untested everywhere (incl. prolific brief working title).
10. **n >= 120 / power** (GPT). Power file built from 460 responses including repeats; label 50/120 as provisional.

Minor: Fig. 1 PNG footer may predate caption fix (Muse); screened Class III Delta-K 0.262 not recomputed inside
compression() (Grok); abstract medians not labelled as medians (Grok); v1 asymmetric vs short-lived Holm .30 vs
.31 rounding (GPT); minimum width gates in the sweep not disclosed (GPT); 19/20 Class III cut by width, all 20 by
height (GPT); 2/40 row-span scrambles enlarge enclosed area (GPT).
