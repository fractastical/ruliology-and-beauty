# Adversarial review v2 — rulioorganism_aesthetics (commit 5407b45)

Reviewers: GPT-6.2 Sol (gpt.json), Muse Wonder 1.0 (muse.json), Grok 4.7 (grok.json; first run died on
connection errors, grok_attempt1_failed.log; the retry completed).

| Reviewer | v1 score | v2 score | v2 verdict | v1 findings closed / partly / open |
|---|---|---|---|---|
| GPT-6.2 Sol | 4 | 5 | post-after-fixes | 8 / 7 / 1 |
| Muse Wonder | 3 | 4 | post-after-fixes | 8 / 6 / 2 |
| Grok 4.7 | 3 | 6 | post-after-fixes | 12 / 3 / 1 |

GPT and Muse: results-traceable gate **fail** (Grok: pass); all three: right-to-publish, authors-agreed, not-a-duplicate **unknown**.

## Remaining findings (merged; Grok's five majors are items 1, 4, 6, 7 and the 40–40 own-pair point in 6)

1. **Ethics / consent** (fatal, GPT; major, Muse): no ethics determination or consent / data-sharing
   statement for either paid pilot. Author chose not to address this round.
2. **Traceability** (fatal, Muse): `studies/rulioorganism_2afc_v2/data/h_tests.json`, the v2 README and
   `rulioorganism_2afc_v2_analysis.py` still pool retests (364/460, t=3.01, "supported") and report BT
   H2/H3 as supported; the paper uses first showings (313/400, t=2.83). One analysis of record needed.
3. **Preregistration draft** pools retests into the confirmatory H1 and double-tests on participants and
   organisms; per-rater binomial classification ignores dependence.
4. **ΔK_struct mislabelled**: the code computes (Shannon − HOE-density) of scramble minus original, i.e.
   HOE_original − HOE_scramble from an external package, not a compressed size; one scramble only;
   0.0 placeholders remain in the pilot JSON.
5. **Row-span scramble** does not "destroy holes": all 40 scrambles keep enclosed background; edges move
   150–374 rows per pair (up to 60 px). Describe as a bundled disruption with measured changes.
6. **"Every symmetric plate exactly symmetric"** holds for binary occupancy only; 0/20 micro-scrambles are
   greyscale-symmetric. The 40–40 tie also mixes in silhouette (only 1 of 8 own-pairs).
7. **Class III definitions differ**: human plates screened on survival, width, spread only (not K/n,
   entropy); v2 crops 19/20 Class III plates to 480 columns. Stop calling them "random".
8. **Spectral slope**: two different α's (5-colour grid in pilot vs binary Hann-windowed in reanalysis);
   band not sourced to comparable processing; sensitive to band choice (85% vs 65% in [1.0,1.3]).
9. **Conjecture vs evidence**: no manipulation of finite persistence; endings cropped; symmetry-matched
   contrast still differs in size/shape.
10. **Reproducibility**: original sweep needs external package, absolute paths, missing dylib; no pinned
    environment; showcase figure rendering script absent.
11. **Lean scope** (GPT): several lemmas hold for any rule (not only symmetric); figure 1 footer says
    "computed and proved"; separate provenance for computation vs proof.
12. Minor: random-grouping arm uses fresh tables and different seeds; Derrida operationalisation; checks
    only in a planning doc; showcase vs regression-run parameters; breakthrough-trajectory bins reuse
    lineages; abstract "no full-size contrast survived" while short-lived did; references not checkable
    offline.
