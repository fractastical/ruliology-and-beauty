# Review v7: merged findings and what we did

| Reviewer | ID | Severity | Finding (short) |
|---|---|---|---|
| gpt | F1 | major | Holding the organism fixed, then, symmetry itself produces a preference of about nine to one in these displays |
| gpt | F2 | major | Those pairs were different organisms, so a third stage |
| gpt | F3 | major | Within a pair the cells and colours are the same; ink counts are identical |
| gpt | F4 | major | so editing as such did not drive choices. |
| gpt | F5 | major | S1 is supported in both stages |
| gpt | F6 | major | when the colour pilot failed to replicate the matched study's evolution effect |
| gpt | F7 | major | We also grew every rule used in our studies |
| gpt | F8 | major | enclosed holes were slightly and consistently disliked; aspect, fill and outline mattered strongly in one stud |
| gpt | F9 | major | The colour pilot and all three symmetry stages used the same screen; we checked before each launch that it app |
| gpt | F10 | minor | our comparison of the two with the picture was done by hand and not saved, so we report the choice but no agre |
| gpt | F11 | minor | Of everything we compared or measured, only symmetry produced a large preference |
| gpt | F12 | minor | row $t$ has at most $2t+1$ cells |
| gpt | F13 | minor | This fits a long line of work in which symmetry is among the strongest predictors of rated beauty for novel pa |
| gpt | F14 | minor | Stage~1 and stage~2 intervals are truncated at $1$. |
| gpt | F15 | minor | a two-stage symmetry study |
| grok | F1 | fatal | PDF: "five forced-choice studies on Prolific (205 raters recruited, 184 analysed after planned exclusions)." T |
| grok | F2 | major | "within a single organism it acts as a cause" and "Holding the organism fixed, then, symmetry itself produces  |
| grok | F3 | major | "Within a pair the cells and colours are the same; ink counts are identical, heights equal in the first direct |
| grok | F4 | major | "the exploratory trait analysis of Section~\ref{sec:traits} found no measure other than symmetry with an effec |
| grok | F5 | major | "40 champions were paired with unselected rules within 17% of their lifetime, and with equal mean lifetime, wi |
| grok | F6 | minor | "a matched study and a two-stage symmetry study with plans written before data collection" |
| grok | F7 | minor | "our comparison of the two with the picture was done by hand and not saved, so we report the choice but no agr |
| grok | F8 | minor | "In judgments of novel graphic patterns, symmetry was the strongest correlate of rated beauty" and "This fits  |
| grok | F9 | nit | "committed to the project repository at 15:39 CET on 12 December 2026; the study was launched at 17:10 the sam |
| grok | F10 | nit | "proves the following, with no sorry and no added axioms" and "Agreement is exact wherever it is claimed" |
| muse | F1 | fatal | (PDF) "205 raters recruited, 184 analysed after planned exclusions" and "These pairs differ in more than symme |
| muse | F2 | major | "within a single organism it acts as a cause" and "Holding the organism fixed, then, symmetry itself produces  |
| muse | F3 | major | "Edited copies have seams, but long straight single-colour runs, the most visible kind, were as common in orig |
| muse | F4 | major | "when the colour pilot failed to replicate the matched study's evolution effect" vs. body: "we do not call it  |
| muse | F5 | major | "the exploratory trait analysis of Section~\ref{sec:traits} found no measure other than symmetry with an effec |
| muse | F6 | major | "Built and ran the second pilot, the matched study, the colour pilot and the two-stage symmetry study on Proli |
| muse | F7 | major | "our comparison of the two with the picture was done by hand and not saved, so we report the choice but no agr |
| muse | F8 | minor | "(3)~Five human studies: two exploratory pilots, a matched study and a two-stage symmetry study with plans wri |
| muse | F9 | minor | "People Strongly Prefer the Symmetric Ones" ; "six further implementations ... which agree exactly wherever we |
| muse | F10 | minor | "10 champion--scramble pairs (M2, using other champions)" and stage-3 make-symmetric "95% (CI 90--100%)" |
| muse | F11 | minor | "This fits a long line of work in which symmetry is among the strongest predictors of rated beauty for novel p |

## Actions

- Stale PDF (fatal in grok/muse, major in gpt): rebuilt with LuaLaTeX; PDF now matches the source (225 recruited, 25 pages).
- Stage 3 causal wording: narrowed to 'preferred the symmetric version under both edits'; edits also change density, alignment and continuity; both edit shares (95%, 10%) reported; 'no more often than chance' removed.
- Ink claim: mirrored copies change ink (0.89-1.12), are narrower in 17/20; shift preserves cells. 'Most visible kind' removed; seams untested.
- Stage 1 and pooled row labelled descriptive; stage-2 vs stage-1 difference interval reported.
- 'Failed to replicate' replaced; 'equal mean' replaced by SMDs; M2 wording fixed.
- Cross-check population narrowed; contributions sentence scoped; five-engine single-organism check added (ports/engines_side_by_side.*).
- H3 status wording aligned with the trait section.
- Wolfram decode: untraceable 'check' field removed from JSON and README; paper says the comparison code was not kept.
- Consent: launch records vs attestation distinguished.
- Literature sentence hedged; no new citations added (not verified in this round).
- Subtitle scoped to forced-choice tests; disclosure title, abstract and 'three-stage' synced.
- Not done: blinded artefact/naturalness check, sham edits, wider literature review, item-level uncertainty.
