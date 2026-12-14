# Review v6 (2026-12-14): merged findings and what was done

Reviewers (blind, same brief and snapshot): GPT-6.2 Sol 5/10 do-not-post; Grok 4.7 5/10 post-after-fixes;
Muse Wonder 5/10 post-after-fixes. Full reports: gpt.json, grok.json, muse.json.

| # | Finding (reviewers) | Action |
|---|---|---|
| 1 | Headline claims symmetry *causes* preference; stages 1-2 compare different organisms (all) | Subtitle, abstract, results, discussion, conclusion rescoped; same-organism mirror test (stage 3, Amendment 3) built and planned before data |
| 2 | Amendment 2 written after stage 1 abandoned the original four-list test (all) | Disclosed in abstract, plan paragraph and limitations |
| 3 | Colour pilot changed several factors; "did not replicate" too strong (all) | Reworded; cross-study difference reported as exploratory (-6.5 pp, CI -12.1 to -0.9) |
| 4 | Trait analysis: pooled table hides per-study effects; coin-flip null ignores raters; "at most 5 points", "none consistent" wrong (all) | Rewritten around per-study estimates; p-values for traits dropped; limits stated |
| 5 | Decoded organism: seed colour chosen by fit, undisclosed; colour mix goes the wrong way; "unstated" wording (all) | Seed choice disclosed, agreement figure removed (not reproducible), directions corrected, hedged |
| 6 | Implementations table overstates scope (GPT, Grok) | Rows narrowed to what each report shows; Wolfram row per recorded run |
| 7 | Counts and numbers: 205 vs 184; 70% -> 6/9; M2 0.552; curation CI 59.8; 40-pair SMDs and medians; lifetime ratios 0.80-1.39; truncated CI marked (all) | Corrected; stage-2 secondary script fixed to first showings |
| 8 | Stage-1 drift numbers not reproducible (Grok) | scripts/rulioorganism_symmetry_stage1_lean.py, data/stage1_lean.json |
| 9 | Stage-1 dataset hash mismatch (GPT) | Deployed images verified byte-identical from the export for all 11 lists; correction note in LAUNCH.md |
| 10 | AI-use attribution inconsistent (Grok) | Aligned |
| 11 | Gates: results-traceable fails (private repo); right-to-publish, authors unknown | Open: needs the author's decision before posting |
