# Does Blind Evolution Produce Beauty?

**The Example of Ruliobiology.**

Joel Dietz, Project Delphi. Draft, December 2026.

- Paper: [`rulioorganism_aesthetics.pdf`](rulioorganism_aesthetics.pdf) (source: `rulioorganism_aesthetics.tex`)
- Summary video (about 2 minutes): [`videos/rulioorganism_summary.mp4`](videos/rulioorganism_summary.mp4)

Darwin argued that beauty can drive evolution: females choosing the most beautiful males over thousands of generations might, he wrote, "produce a marked effect". Stephen Wolfram "evolves" simple cellular automata, rules on a grid that grow a pattern from a single cell, by keeping random changes that let the pattern live longer before it dies out. He calls the results rulioorganisms, and his essay borrows Darwin's phrase "endless forms most beautiful". Yet nothing in the process aims at beauty. So what, if anything, makes people find some of these forms beautiful?

In five online studies, 225 people took part (202 analysed after exclusions) and repeatedly chose the more beautiful of two forms. Evolved forms barely beat matched forms that were never evolved (random symmetric rules that also die out, matched on width, ink and holes in the 300-row crops shown, though living about half as long; 53.5% of choices in our largest study, whose plan was written in advance, though one of its four pair lists went the other way, 43%); a smaller exploratory pilot in colour, which changed several things at once, estimated 47% (95% CI 42–52%); the two are not comparable as a replication, and the matched study cannot rule out effects up to about 56%. Forms picked by a rough proxy for one of Wolfram's own examples were not reliably preferred to randomly chosen other evolved forms (54%). Simple image traits (holes, ragged edges, texture, colour, shape), fitted one at a time, had pooled effects within about 5 points of chance; single studies moved some by up to about 18 points, but none of those large effects repeated, and a few small ones, such as a slight dislike of holes, pointed the same way in every study.

The largest and most consistent preference among the contrasts we designed was for symmetric forms. In a follow-up study of three small stages (8, 19 and 18 raters analysed), the later ones designed after seeing earlier results, people chose a symmetric form over an asymmetric one about nine times in ten, and when we edited the same organism in two ways that did not isolate symmetry (mirroring one half, which changes width and shape; or shifting one half, which leaves a visible seam and changes height and display scale; the symmetric version was also denser on average), they chose the symmetric version under these edits on 92.5% of choices. We did not test Darwin's question, whether beauty can drive evolution; we tested its converse, whether blind selection for long life produces forms people prefer, and found that evolved forms added little preference relative to matched unselected forms in these displays. The one strong preference was for the symmetric versions in these tests, although our edits did not isolate symmetry itself from density, width and seams; in this model symmetry is built into the rules by the model's design rather than produced by evolution.

| Evolution: keep each random change to the rule if the pattern then lives at least as long | Early rows freeze while the rest keeps changing |
|---|---|
| ![evolution](videos/gif/evolution.gif) | ![rows freeze](videos/gif/rows_freeze.gif) |
| **Five engines, one organism, identical cell for cell** | **The same organism with and without symmetry: 92.5%** |
| ![five engines](videos/gif/five_engines.gif) | ![same organism](videos/gif/same_organism_symmetry.gif) |

| Contrast | Share choosing the first form |
|---|---|
| Evolved vs. matched unevolved, grey crops (n=101) | 53.5% |
| Evolved vs. lifetime-matched unevolved, colour (n=36, exploratory) | 47% |
| Wolfram-like picks vs. random champions (n=36, exploratory) | 54% |
| Image traits (holes, outline, texture, complexity, colour, shape) | within a few points of 50%, pooled |
| Symmetric vs. upright asymmetric organisms (n=19) | 90% |
| Same organism, symmetric vs. edited to break or create symmetry (n=18) | 92.5% |

Read the paper for the caveats: small samples, plans committed to a repository but not filed with a public
registry, a symmetry plan amended three times (twice after seeing data), and edits in the last test that change
more than symmetry.

## What is here

| Path | Contents |
|---|---|
| `studies/rulioorganism_2afc/`, `rulioorganism_2afc_v2/` | the two early pilots |
| `studies/rulioorganism_2afc_v3/` | the matched study: `PREREGISTRATION.md`, `LAUNCH.md`, stimuli, trial lists, `data/` |
| `studies/rulioorganism_v4_pilot/` | the colour, whole-life pilot |
| `studies/rulioorganism_symmetry/` | the symmetry study: plan with Amendments 1-3; stage 1, `stage2_upright/`, `stage3_mirror/` |
| `studies/beauty_features/` | exploratory trait analysis |
| `studies/wolfram_figures/` | the rule decoded from one essay figure (the essay's images are not included) |
| `studies/deployed_dataset_check.json` | images participants saw vs. committed datasets, all 13 lists |
| `scripts/` | every analysis, stimulus, figure and video script |
| `ports/` | Rust, Wolfram Language and viewer ports, and cross-checks, including `engines_side_by_side.*` (five engines, one organism, identical cell for cell) |
| `morphoeval/lean/` | the Lean 4 model and lemmas |
| `reviews/rulioorganism_aesthetics/` | seven rounds of adversarial review by other language models, and what changed |
| `figures/`, `data/` | paper figures and pilot data |

**Data privacy.** Response files use pseudonyms. Prolific participant IDs, raw exports and Wolfram's essay
images are not in this repository. The 24-character hex IDs in `LAUNCH.md` files are Prolific *study* IDs.

**Reproducing.** Scripts declare their Python dependencies inline; run them from the repository root with
`uv run scripts/<name>.py`. Some cross-checks need sibling checkouts (the Lean project, and
[shimmeringvoid/ruliobiology](https://github.com/shimmeringvoid/ruliobiology)), as each script's header says.

This repository is a snapshot of the paper's materials, made without the history of the private project
repository it came from.
