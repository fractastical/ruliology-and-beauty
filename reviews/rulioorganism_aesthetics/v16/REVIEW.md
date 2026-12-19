# Review round 16 (2026-12-19): confirmation round, merged findings and actions

Scores: Muse Wonder 7, GPT-6.2 Sol 7, Grok 4.7 7 (elicited opinions; highest so far). All three: post after fixes.
Numbers recounted from raw files: 56, 174 and 67; none differs from the paper.
Gates: is-a-paper, authors-named-and-agreed, results-traceable, track-declared pass (3/3); not-a-duplicate pass
(GPT) or unknown (Muse, Grok: rests on the author's statement); right-to-publish pass (Grok) or unknown (Muse, GPT:
rests on the author's statement; no ethics review).

Applied after the round (changes the PDF; wording only, no result changed):
- Limitations (Grok, wrong): plans were committed to the author's private working repository and later copied to the
  public one, whose commit times do not show when they were written; not filed with a registry.
- Abstract: "the largest and most consistent preference among the contrasts we designed"; evolved forms "added
  little preference relative to matched unselected forms in these displays".
- Introduction: "This paper tests all three" replaced by what was actually compared and tested.
- Shared taste: "a preference for the symmetric versions under these edits was shared by these raters".
- Traits: "some study-specific point estimates were large, with no comparably large estimates in the other studies".
- Symmetry stages 1-2: mirror agreement of asymmetric plates as means with ranges (58%, 45-75%; 56%, 39-67%).
- Colour pilot: tied raters added (15 below, 10 above, 11 at one half).
- Implementations table: shimmeringvoid evolution reported as medians and the rank test, similarity not otherwise
  tested.
- Lean, as reviewers asked: Ruliobiology.lean kernel-checked with `lean` (no errors); `#print axioms` on all 31
  theorems shows only propext, Classical.choice and Quot.sound, no sorryAx and no added axioms.
- Public repository: every file the paper names exists there.

Not done: consent text archived per launch; centre-seam artefact measure; shown-pair balance file for the colour
pilot; primary-source recheck of the Darwin quotation and Wolfram URLs.
