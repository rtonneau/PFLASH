# Machine check at 1 Gy: sphy-21-19 against sphy-21-23

Study `2026-12-20__r01-machine-check`, 2026-12-21. Run R01 of the article `uhdr-geant4`.

## Verdict

**Both machines give identical results.** For both reaction sets, the species file of the same-seed run is
byte-identical on the two machines: the same count of every species at every recorded time. The pass criterion is met.
The main runs can be shared between the machines.

## Set-up

500 keV electrons (packets of `2026-12-01__dose-rate-phsp500-10um-1Gy`), 1 Gy, 1e4 Gy/s, 21 % O2, pH 7, fast acid-base
treatment, IRT_syn with a partner search every 1 us, 1 ms after beam-off. Pristine Geant4 11.4.3. Same seeds and same
electrons in all four runs.

| Case | Reactions | Runs |
|---|---|---|
| `uhdr` | UHDR example | 1 on each machine |
| `ton` | Tonneau 2025 | 1 on each machine |

Program: `history.exe` from commit 859e084 (simulation code unchanged since 6087b2d, the merge of pull request 19), SHA-256
`2c3c38bc8005...` on both machines. The Geant4 DLLs are separate builds and their hashes differ. The `dirty` flag in the
stamps comes from one modified line of `docs/studies/INDEX.md`.

Criterion fixed before the runs: identical counts of every species at every recorded time, for both sets. Differences in
reactant order or in the last digit of a time are allowed in the reaction log.

All four runs succeeded through orket. The files from sphy-21-23 were copied here and checked by SHA-256 (19 of 19).

## Results

| File | `uhdr` | `ton` |
|---|---|---|
| `species.csv` (93 times; 16 or 17 species) | identical | identical |
| `species_age.csv` | identical | identical |
| `activations.csv` | identical | identical |
| `reactions.csv` | same reactions, row by row | same reactions, row by row |
| `ledger.json` | 3 lines differ | 3 lines differ |

- **Reaction log.** Same number of rows (68,081 and 66,058), and every row is the same reaction at the same place. 7,969
  (`uhdr`) and 512 (`ton`) rows write the two reactants in the other order or differ in the last bit of the time (relative
  difference at most 5.5e-16). Allowed by the criterion.
- **Ledger.** Only the config path, the electron library path and the wall time differ.

## Run time

| Case | sphy-21-19 (10 cores) | sphy-21-23 (6 cores) |
|---|---|---|
| `uhdr` | 35,277 s (9.8 h) | 35,940 s (10.0 h) |
| `ton` | 39,829 s (11.1 h) | 40,472 s (11.2 h) |

One run is one process: the extra cores reserved on sphy-21-19 did not make it faster. About 7.5 h (`uhdr`) and 8.3 h (`ton`) go to the beam
(116 us), the rest to 1 ms after it. At this cost the 420 runs planned for R03 need about 4,400 run-hours. R02 must
measure memory and decide how many runs each machine takes at once.
