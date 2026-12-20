# Fast against full acid-base treatment in `history`

**Replaced by [the second study](fast-acid-base-validation-2.md), run with the corrected program.**

Study `2026-12-19__fast-acid-base-validation`. **Interim report, 2026-12-20:** the 320 runs of the
H2O2 comparison are complete; the 6 runs of the O2- + O2- check (`dis-*`) were stopped.

## Verdict

**The fast mode does not pass.** H2O2 at 1 ms agrees for Tonneau2025, not for UhdrExample.
**But the full mode is not a valid reference either:** once molecules have lived long enough to
convert between their acid and base forms, its radical-radical reactions are too slow, up to about
9 times at 1 Gy/s. The comparison therefore cannot say which H2O2 yield is right.

## Set-up

500 keV electron tracks (packets of `2026-12-01__dose-rate-phsp500-10um-1Gy`) in a 4 um reflecting box, 0.1 Gy,
pH 7, IRT_syn, pristine Geant4 11.4.3. 20 repeats; fast and full use the same tracks and seeds.
Criteria fixed before the runs: the 95 % interval of H2O2 fast/full at 1 ms after beam-off lies within
5 % per case and within 2 % pooled per reaction set.

Two machines, same executable (SHA-256 `b646e6e0e4c6...`). 79 finished runs came from sphy-21-23, all files
checked by SHA-256. Four same-seed runs gave identical species files on both; their reaction
logs differ only in the order in which the two reactants of some reactions are written.

## H2O2 at 1 ms after beam-off

G in molecules per 100 eV, mean ± standard error; ratio with its paired 95 % interval.

| Set | O2 | Gy/s | G full | G fast | fast/full | within 5 % |
|---|---|---|---|---|---|---|
| UhdrExample | 21 % | 1 | 0.977 ± 0.013 | 0.954 ± 0.015 | 0.976 ± 0.025 | yes (just) |
| UhdrExample | 21 % | 1e3 | 0.857 ± 0.011 | 0.891 ± 0.013 | 1.039 ± 0.022 | **no** |
| UhdrExample | 21 % | 1e6 | 0.868 ± 0.008 | 0.885 ± 0.012 | 1.020 ± 0.023 | yes |
| UhdrExample | 0 % | 1 | 0.922 ± 0.011 | 1.075 ± 0.010 | 1.166 ± 0.032 | **no** |
| UhdrExample | 0 % | 1e6 | 0.758 ± 0.011 | 0.788 ± 0.007 | 1.040 ± 0.024 | **no** |
| Tonneau2025 | 21 % | 1 | 1.099 ± 0.009 | 1.086 ± 0.012 | 0.989 ± 0.017 | yes |
| Tonneau2025 | 21 % | 1e3 | 0.914 ± 0.013 | 0.929 ± 0.014 | 1.016 ± 0.024 | yes |
| Tonneau2025 | 21 % | 1e6 | 0.924 ± 0.015 | 0.936 ± 0.012 | 1.012 ± 0.026 | yes |

Pooled: UhdrExample 1.048 ± 0.012 (limit 2 %, **no**); Tonneau2025 1.005 ± 0.011 (yes).

![Fast relative to full](fast-acid-base-validation/fast_vs_full_h2o2.png)

Agreement on H2O2 hides a disagreement on the radicals. At 1 Gy/s the fast mode keeps 0.27 (UhdrExample)
and 0.32 (Tonneau2025) times the OH of the full mode, and 0.75 to 0.76 times the O2-. At 1e3 and 1e6 Gy/s OH differs by
5 to 11 %.

## Which mode follows the rate constants?

Between 0.1 and 1 ms after beam-off, the rate constant each mode really shows was computed from its reaction log and its
molecule numbers, assuming well-mixed molecules in the box. Nominal OH + O2-: 1.07e10 /M/s (UhdrExample), 8.0e9 (Tonneau2025).

| Set, 21 % O2 | Gy/s | OH + O2-, full | OH + O2-, fast |
|---|---|---|---|
| UhdrExample | 1 | 1.2e9 ± 0.1e9 | 8.0e9 ± 0.5e9 |
| UhdrExample | 1e3 | 4.7e9 ± 0.1e9 | 6.3e9 ± 0.1e9 |
| UhdrExample | 1e6 | 4.4e9 ± 0.1e9 | 6.6e9 ± 0.1e9 |
| Tonneau2025 | 1 | 1.2e9 ± 0.1e9 | 6.2e9 ± 0.4e9 |
| Tonneau2025 | 1e3 | 3.6e9 ± 0.1e9 | 4.7e9 ± 0.1e9 |
| Tonneau2025 | 1e6 | 3.5e9 ± 0.1e9 | 4.7e9 ± 0.1e9 |

- OH + OH shows the same: at 1 Gy/s the full mode is 6 times (UhdrExample, 21 % O2) and 13 times (0 % O2) slower than the
  fast mode.
- The conversions with the bulk run at the expected rates in the full mode (OH 1.26e3 /s, O2- 4.8e3 /s). The fault is in the
  reactions between molecules, not in the conversions.
- The full mode is much worse at 1 Gy/s, where molecules are older (beam of 0.1 s), than at 1e3 and
  1e6 Gy/s. So its error depends on the dose rate and can create a false dose-rate effect.
- The fast mode is nearer the nominal rate but still 20 to 40 % below it. The well-mixed
  assumption (tracks are not uniform) and the walls (IRT ignores them) may explain part of this; it is not tested.

**Cause (found 2026-12-20):** the partner search of IRT_syn in Geant4 11.4.3. (1) Molecules made by a reaction with H3O+,
OH- or H2O of the bulk get no partner; this hits the full mode most. (2) Partners are searched only within 0.5 um and the
search is not repeated; this slows both modes and `legacy` by about 30 % over 1 ms. `history` now corrects both
(`PartnerSearch.hh`, checked against the rate equations). **These runs were made before the correction: do not use their yields.**

## Run time

Mean wall time, full / fast: 4452 / 103 s and 5294 / 126 s at 1 Gy/s with 21 % O2; 1.5 to 10 times longer for full in the
other cases.

## Consequences

- The comparison must be rerun with the corrected program.
- Earlier studies (`legacy`) are affected beyond about 1 us.
- The 6 `dis-*` runs (O2- + O2- count) were stopped on 2026-12-20 for the same reason; that check is still to be done.

Analyses: `analysis/h2o2-fast-vs-full` and `analysis/effective-rates` of the study (scripts `fast_vs_full_analysis.py`,
`fast_vs_full_rates.py` in `examples/dose-rate-study/studies`).
