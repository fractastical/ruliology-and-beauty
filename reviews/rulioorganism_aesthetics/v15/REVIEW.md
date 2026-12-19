# Review round 15 (2026-12-19): merged findings and actions

Confirmation round on the version intended for posting, with the author's gate confirmations
(AUTHOR_CONFIRMATIONS.md) and the new scripts/reproduce_human_tables.py.

Scores: Muse Wonder 6, GPT-6.2 Sol 6, Grok 4.7 6 (elicited opinions). All three: post after fixes.
Numbers recounted from raw files: 42, 42 and 63; none differs from the paper. The reproduction script ran clean
for all three (169/169).
Gates: is-a-paper pass (3/3); authors-named-and-agreed pass (3/3); track-declared pass (3/3); not-a-duplicate
pass (GPT) or unknown (Muse, Grok: rests on the author's statement); right-to-publish pass (GPT) or unknown (Muse,
Grok: rests on the author's statement, no ethics review); results-traceable pass (Grok) or unknown (Muse, GPT:
coverage claim of the reproduction script too broad).

Applied after the round (changes the PDF):
- Abstract: "The one large preference was for symmetric forms"; stage 3 stated as the symmetric version preferred
  under two edits, with each edit's confounds (mirroring changes width and shape; shifting leaves a seam and changes
  height and display scale; symmetric version denser on average). Same wording at the stage 3 result.
- Abstract: the matched study's 53.5% now notes that one of four pair lists went the other way (43%).
- Symmetry result: stages 2 and 3 labelled sequential follow-ups, designed after earlier results, not the first
  planned 40-rater test; no adjustment across stages; scope limited to these rule families and raters.
- Data section: the reproduction script's coverage stated exactly (169 selected values; what it does and does not
  cover; speed flag taken as given).
- Contributions: "five further implementations plus a GPU viewer"; implementations table: "all 521 stored symmetric
  study rules (79 champions, 442 unselected)" and "distributional comparison".
- Figure 2 row relabelled "Same organism, symmetric version under two edits".
- Symmetry PREREGISTRATION.md: dated note correcting Amendment 3's stimulus description and Amendment 2's
  "symmetry itself" reading; the amendments themselves are left as written.

Not done: retitle to name lifetime selection (GPT, Grok; the author chose the title); consent text archived per
launch; centre-seam artefact measure; saved C-Lean output; library check of every reference.
