# Adversarial review of "Ruliology and Beauty", v1: merged report

Reviewed: commit `d4e7565` (checksums in [`REVIEWED_SHA256.txt`](REVIEWED_SHA256.txt)), 11 December 2026.
Brief: [`BRIEF.md`](BRIEF.md). Raw reviews: [`gpt.json`](gpt.json), [`grok.json`](grok.json), [`muse.json`](muse.json).

**Verdict: do not post (3 of 3 reviewers).** Nothing has been posted, and no finding below has been fixed yet.

| Reviewer | Score (1-10) | Confidence (1-5) | Verdict | Numbers confirmed / differ / not checkable | Findings |
|---|---:|---:|---|---|---|
| GPT-6.2 Sol | 4 | 4 | do-not-post | 157 / 12 / 15 | 1 fatal, 15 major, 5 minor |
| Grok 4.7 | 3 | 4 | do-not-post | 22 / 5 / 2 | 3 fatal, 7 major, 4 minor, 1 nit |
| Muse Wonder | 3 | 4 | do-not-post | 31 / 6 / 2 | 3 fatal, 11 major, 4 minor |

Three reviewers from three providers, blind to one another; none drafted the paper. Scores are elicited opinions.
They read the Lean file and did not compile it. No references were looked up online. This merge was written by
Claude, which edited the paper and built the studies, so "rechecked" means a recount by a builder, not an
independent check.

## A. Must be settled before any posting

| # | Finding | Found by | Rechecked |
|---|---|---|---|
| 1 | **Ethics and consent are undocumented** for two completed paid pilots. This shows a documentation gap; it does not show that consent was absent. | all three (fatal: GPT, Muse; major: Grok) | Yes. v1 README: "no ethics exemption". v2 draft: consent text is a placeholder. Only the author can resolve this. |
| 2 | **Invalid test.** Delta K 0.329 vs 0.000 (p = 4.18e-31, delta = +1) compares champions with zeros the script assigns. The abstract also labels the 0.094 to 0.329 comparison (vs short-lived) as "over scrambled controls". | all three (fatal: Grok) | Yes: `rulioorganism_aesthetics_pilot.py`, `ms["Delta_K_struct"] = 0.0`. |
| 3 | **Human data do not establish viable-persistence aesthetics.** sym_long vs Class III is null across raters (p = 0.27), the micro-scramble ties, short-lived is confounded, and H2's interaction is not tested. Symmetry and silhouette explain the results more simply. Title, subtitle and "Supporting H1 & H2" overclaim. | all three | Yes for the numbers. |
| 4 | **"Lean-verified" overreaches.** The cross-check covers 5 symmetric lineages at 300 mutations / cap 400, not the 200-lineage sweep at 2,000 / 1,500. Theorems on palindromes, excision and the ratchet are narrower than the prose. | all three | Yes for the 5 lineages and the theorem names; the theorem wording was not reread in full. |
| 5 | **"Out of sample" is wrong.** LOOCV refits weights on features already picked from the same plates and raters. | all three | Yes: features are fixed in `rulioorganism_2afc_analyze.py`. Selection from the same data is inferred from the six-feature screen. |

## B. Major, fixable by editing or reanalysis

| # | Finding | Found by | Rechecked |
|---|---|---|---|
| 6 | **Row-span scramble does not keep the outline**: endpoints are shuffled too. GPT: all 40 pairs change edges. The wording was Claude's error. | GPT, Grok | Yes, in the code; GPT's counts not redone. |
| 7 | **Missing null**: Delta K does not differ between champions and Class III (0.329 vs 0.262). | Grok | Yes, p = 0.195. |
| 8 | Retests counted as data: 81-9 is 63-7 on first showings. | all three | Yes; the per-rater p is unchanged (0.0215). |
| 9 | Class III controls were filtered on high damage (delta >= 0.35), width and entropy, then delta is reported as a finding. | all three | Partly: the K/n and H filters seen in code. |
| 10 | Spectral slope uses only the top 512 rows, not whole organisms. | GPT, Grok | Yes, in the code. |
| 11 | "Enclosed voids" counts any gap between a row's end cells, not enclosed holes. | GPT, Muse | No. |
| 12 | "Symmetry doubles lifetime" confounds symmetry with search space (74 vs 124 mutable sites). | all three | No. |
| 13 | v2: lead with the 0.78 first-showing mean and sign test (p = 0.11); the by-organism p-value reuses the same 10 raters. | all three | Yes for 313/400 and p = 0.11. The abstract omits the sign test; section 6.3 gives it. |
| 14 | Uncorrected multiple tests; only the confounded short-lived contrast survives Bonferroni. | all three | Yes, from the printed p-values. |
| 15 | Code is not portable: hardcoded local paths, unpinned external metrics. | GPT, Muse | Partly. Muse's "fatal" includes files left out of the review snapshot by Claude. The hardcoded paths are real. |
| 16 | Symmetry measure may be off by a pixel for odd-width plates; GPT says fixing it changes rho from 0.255 to 0.532. | GPT | No. Check before relying on rho = 0.26. |

## C. Minor

- Wrong 7 Dec batch ID; should be `01a24de5-855f-779c-a325-c6c58bc244a3` (all three; rechecked).
- Small table errors: strict Bradley-Terry column, two SDs, short-lived intervals (GPT, Grok; not rechecked).
- SE and SD mixed under one +/- sign (Grok, Muse). Figure 3 says 100 "Lean-verified" lineages and clips 65 of 79 Class III points (GPT). Not rechecked.
- `wolfram2024` does not identify one work; no citations on symmetry preference or processing fluency.
- No AI disclosure, ethics or data statement in the PDF; stale README and brief status lines.
- The brief says 16 pages; the reviewed PDF has 17. Claude's error.

## Posting gates (`alphaxiv_rubric.yaml`)

| Gate | Result |
|---|---|
| is-a-paper | pass (3/3) |
| not-a-duplicate | unknown (3/3): needs a search |
| authors-named-and-agreed | unknown (3/3): needs the author's confirmation |
| right-to-publish | **fail** (Grok), unknown (GPT, Muse): ethics and consent |
| results-traceable | **fail** (3/3) |
| track-declared | pass (3/3) |

Any failed gate blocks posting.

## What held up

Most recounted numbers matched, including the 40-40 tie, 64-26, 313/400 and the natural-scene slope figures.
GPT matched all 240 plate hashes. No `sorry` or added axiom was found in the Lean file.

## Proposed order of work

1. Author: establish what ethics review applied and what consent text participants saw.
2. Remove or correct findings 2, 4, 5, 6 and 8, the IDs and the table errors.
3. Retitle and reframe as exploratory; put the nulls in the abstract; add limitations.
4. Check finding 16, then reanalyse on first showings with corrected tests.
5. Make the code portable, and send the new version back to the same three reviewers.
