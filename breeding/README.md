# Breeding study (prototype, not launched)

Tests Darwin's side of the question: does evolution produce forms people prefer when people choose which forms
survive? A participant sees 8 whole-life rulioorganisms (asymmetric rule family, so symmetry is not built in),
clicks the most beautiful, and the choice becomes the parent of 7 one-change offspring; 20 screens per person.

- `app/engine.js`: the model, checked against `scripts/rulioorganism_reanalysis.py` (`grid_of`) on 80 rules
  (lifetime, width, cell count and death all identical).
- `app/index.html`: the breeding page. Prototype only: nothing is sent anywhere; the record can be downloaded.
  `?seed=N` replays a session's options.
- Starting forms: from the all-blank rule, keep random changes that let the pattern live at least as long, until
  it lives 20 rows (as in Wolfram's evolution; most random rules die after one row).
- Offspring: one rule entry changed to another colour; kept only if the pattern visibly changes, dies within
  1,000 rows and lives at least 12.

Planned comparison arms (computer, no participants): lifetime-only selection and random drift with the same number
of changes. Then fresh raters compare final forms from the three arms. Not yet designed in detail or registered.
