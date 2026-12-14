# Review round 8 (2026-12-15): merged findings and actions

Reviewers (blind, same brief, same snapshot; hashes in REVIEWED_SHA256.txt): GPT-6.2 Sol (Part 2 score 6),
Grok 4.7 (7), Muse Wonder (6). All three confirmed the PDF now matches the source (25 pages, 225/202) and
recounted the stage 3 numbers exactly from the responses.

| Finding | Raised by | Verified? | Action |
|---|---|---|---|
| Conclusion/discussion still say appeal "lies mostly in" symmetry; stage 3 symmetric side is also denser in both directions (ink SMD +0.70 make, +0.38 break) | all three (major) | yes, from manifest.csv | Abstract names the density confound; conclusion, discussion and H2 status scoped to forced choices, these displays and these organisms |
| Contributions say the plan was amended twice; it was amended three times | all three | yes | Corrected |
| Colour pilot phrased as the effect "did not hold" | gpt, muse (major) | yes | "was not seen in a colour pilot that changed the display, controls and champions at once" |
| Artefact measure (vertical runs) cannot see the mirror centre seam or the shift's horizontal break | grok, muse | yes, by reading the script | Paragraph now says the seams exist and the measure does not detect them |
| Cross-check sentence "patterns people rated do not depend on our code" too broad | gpt (major), muse | yes | Limited to the stored symmetric rules; excludes asymmetric, edited, scrambled, Class III images and rendering |
| Colour-pilot balance quoted for the candidate pool, not the 40 pairs shown | gpt | yes; recomputed 0.08 / 0.00 / 0.00 (log lifetime, log width, ink); curation pairs width 0.71, ink -0.68 | Replaced with shown-pair figures |
| Table row says "first-pilot" plates; the check used the second pilot | muse | yes (ports/crosscheck.py) | Corrected in row and caption |
| Intro says the essay "does not say" how examples were chosen | gpt, muse | yes | Hedged to "we found no statement" |
| "may be larger than such studies usually report" unsupported | all three | yes | Deleted |
| Launch time 17:10 not in any file | grok | yes | Removed; also note that commit times are not independent proof |
| v3 ink SMD printed 0.01, actual 0.005 | grok | yes | Corrected |
| Decoded Wolfram rule had no stored checks | grok, muse | yes | New scripts/wolfram_rule_diagnostics.py writes complete / conflict-free / reflection-symmetric / quiescent into the JSON |
| Lean genome-congruence wording: agreement on blank triple only if that window occurs | gpt | yes | Reworded |
| Figure caption: symmetry-trait interval crosses band edge | muse | yes (0.53-0.71) | Reworded |
| Trait models: rater-only clustering, per-trait subsets, no multiplicity control | gpt, muse | yes | Stated as limits in the traits section |
| Repository not public / results-traceable gate | all three | was true at review time | Data section now cites the public repo fractastical/ruliology-and-beauty; raw exports stay private |
| Deployed-image check file missing from snapshot | grok | file exists, committed (studies/deployed_dataset_check.json); snapshot path list omitted it | Included in the public repo |
| Corrections chronology stops at round 6 | gpt | yes | Rounds 7 and 8 added |

Not done: a real review of the symmetry-preference literature; a seam/naturalness test with observers;
sham edits; item-level (plate/pair) clustering in the trait models; consent and right-to-publish gates
(decisions for the author, not fixable in the text).
