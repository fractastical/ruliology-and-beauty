# v3 part 1 launch record (2026-12-12)

Committed and pushed before any participant data was collected. The analysis plan is
`PREREGISTRATION.md` as of commit 091a383 (2026-12-12 15:39 +0100), unchanged since.

## Stimuli and uploaded datasets (SHA-256)

- Plate set: `ad02a8bc20f7f0eda9743d441d68324a79bc0c4344fe1bd545e1f70b335c6526` (`stimuli_draft/balance.json`)

| list | taskbuilder_dataset.json (uploaded to Prolific) | trial_key.csv |
|---|---|---|
| 0 | 489836b2526ffe9b4295d6ee5f204b2cdc1e6e3afa3001d4a181f2dbf31c58db | 89a9a911c5294cedf0f1a760061c86e13b5d7a4f86083308a011577e6c3be13a |
| 1 | e86a44d3f085901947b87edc2a109a819f9e0470dbaa74462fdafc3f57835803 | 701471ed46b80730d3047fe1216e385e5ca76dffe46d47275b4f4291f621ef7b |
| 2 | 4540f253d4158646a1ac15a2669a2598d6dec47bcb95022357b160d2618a4cf6 | 49f21f479f5d0ae1272afd67c644d101f2d4f7dad37618a74583c192475fdcd8 |
| 3 | bb58fbc19f0fd9003ef76b3474b7eed0506ad27fb009a82ce05436fdfc34b68a | ca942672883948b1134758af64f38d20f3a5129a3654681391e97dc68670a178 |

The datasets are not committed (about 0.5 MB each, base64 plates); regenerate them with
`scripts/rulioorganism_v3_trials.py` (seed 20261213) and check against these hashes.

## Prolific setup

One Task Builder batch and one study per list, in project "Rulioorganism aesthetics (viable-persistence 2AFC)".

| list | study id | places |
|---|---|---|
| 0 | 6b1d6bff7fa795e23d520274 | 29 |
| 1 | 6b1d6cbfe664815367375f82 | 29 |
| 2 | 6b1d6d6393392e57f6be35a3 | 29 |
| 3 | 6b1d6b320300f9c085233e3e | 28 |

- All studies: 24 tasks per participant, 3 minutes estimated, $0.80 reward ($16/h), desktop only.
- Filters: approval rate 95-100, normal or corrected vision = Yes, fluent English.
- Excluded: participants of the ECA pilot, both rulioorganism pilots, and every other v3 list
  (so no one can rate two lists).
- Cost quoted by Prolific: $92.00 rewards + $30.69 platform fee = $122.69.
- Consent text is on the task intro screen (see `ETHICS.md`); no ethics determination was sought.
