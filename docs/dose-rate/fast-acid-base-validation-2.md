# Fast against full acid-base treatment in `history`, corrected program

Study `2026-12-20__fast-acid-base-validation-2`, 2026-12-20. It repeats `2026-12-19__fast-acid-base-validation`
([report](fast-acid-base-validation.md)) after the correction of the partner search
([faults and corrections](irt-syn-partner-search.md), PR 18).

## Verdict

**The fast mode meets every criterion except one, which it narrowly misses.**

- All 8 cases are within the 5 % limit.
- Pooled over UhdrExample: 0.997 ± 0.008, within the 2 % limit.
- Pooled over Tonneau2025: 0.989 ± 0.010. The interval reaches -2.07 %, so **this criterion fails**. It also just
  excludes 1: the fast mode may give about 1 % less H2O2 with this set.

The large disagreements of the first study are gone, for H2O2 and for the radicals.

**Use:** for the main electron runs of the article `uhdr-geant4`, the author chose the fast mode for Tonneau2025, with the
possible 1 % bias stated and a few full runs at 1 and 1e6 Gy/s as a check. The article's run plan applies it to UhdrExample too.
No repeats were added after seeing the result.

## Set-up

500 keV electron tracks (packets of `2026-12-01__dose-rate-phsp500-10um-1Gy`) in a 4 um reflecting box, 0.1 Gy, pH 7,
IRT_syn, partner search every 1 us, pristine Geant4 11.4.3. 20 repeats per case; fast and full use the same tracks and
seeds. No case combines Tonneau2025 with 0 % O2.

Criteria fixed before the runs: the 95 % interval of H2O2 fast/full at 1 ms after beam-off lies within 5 % of 1 per case
and within 2 % pooled per reaction set.

320 of 320 runs succeeded, all through orket: repeats 1 to 10 on sphy-21-19, 11 to 20 on sphy-21-23. Same executable
(SHA-256 `2c3c38bc8005...`), built from commit b3c305c; the uncommitted changes in the stamps are documents and analysis
scripts. The files from sphy-21-23 were checked by SHA-256.

**Machine check.** Two same-seed runs (`fast-uhdr-o2-1e3` and `full-uhdr-no-1e6`, r001) gave identical species files on both
machines. Their reaction logs hold the same reactions; they differ in the order in which the two reactants are written and, for
three reactions, in the last digit of the time.

## H2O2 at 1 ms after beam-off

G in molecules per 100 eV, mean ± standard error; ratio with its paired 95 % interval.

| Set | O2 | Gy/s | G full | G fast | fast/full | within 5 % |
|---|---|---|---|---|---|---|
| UhdrExample | 21 % | 1 | 0.935 ± 0.014 | 0.944 ± 0.012 | 1.009 ± 0.019 | yes |
| UhdrExample | 21 % | 1e3 | 0.944 ± 0.011 | 0.926 ± 0.010 | 0.982 ± 0.025 | yes |
| UhdrExample | 21 % | 1e6 | 0.956 ± 0.010 | 0.940 ± 0.013 | 0.983 ± 0.024 | yes |
| UhdrExample | 0 % | 1 | 1.037 ± 0.012 | 1.036 ± 0.008 | 0.999 ± 0.021 | yes |
| UhdrExample | 0 % | 1e6 | 0.814 ± 0.010 | 0.827 ± 0.010 | 1.017 ± 0.028 | yes |
| Tonneau2025 | 21 % | 1 | 1.068 ± 0.014 | 1.069 ± 0.013 | 1.001 ± 0.024 | yes |
| Tonneau2025 | 21 % | 1e3 | 1.011 ± 0.008 | 0.995 ± 0.010 | 0.985 ± 0.018 | yes |
| Tonneau2025 | 21 % | 1e6 | 1.022 ± 0.010 | 1.004 ± 0.012 | 0.982 ± 0.022 | yes |

Giving each case the same weight changes the pooled values by less than 0.1 %: 0.998 ± 0.008 and 0.989 ± 0.010.

![Fast relative to full](fast-acid-base-validation-2/fast_vs_full_h2o2.png)

With 21 % O2, the fast mode is 1.5 to 1.8 % lower at 1e3 and 1e6 Gy/s for both sets, and not at 1 Gy/s. No single case shows
this clearly, since every interval includes 1, but a bias of this size that depends on dose rate is not excluded.

## Radicals

Number left at 1 ms, fast/full, with its 95 % interval:

| Set | O2 | Gy/s | OH | O2- |
|---|---|---|---|---|
| UhdrExample | 21 % | 1 | 1.057 ± 0.069 | 0.999 ± 0.026 |
| UhdrExample | 21 % | 1e3 | 1.029 ± 0.025 | 1.016 ± 0.016 |
| UhdrExample | 21 % | 1e6 | 1.019 ± 0.023 | 1.011 ± 0.016 |
| UhdrExample | 0 % | 1 | 0.975 ± 0.045 | 1.178 ± 0.207 |
| UhdrExample | 0 % | 1e6 | 0.994 ± 0.018 | 1.011 ± 0.113 |
| Tonneau2025 | 21 % | 1 | 1.007 ± 0.060 | 1.022 ± 0.027 |
| Tonneau2025 | 21 % | 1e3 | 1.012 ± 0.019 | 1.004 ± 0.014 |
| Tonneau2025 | 21 % | 1e6 | 1.023 ± 0.026 | 1.015 ± 0.012 |

Only two intervals exclude 1, both narrowly: OH with UhdrExample at 1e3 Gy/s and O2- with Tonneau2025 at 1e6 Gy/s. In the
first study the fast mode kept about 0.3 times the OH of the full mode at 1 Gy/s.

## Rate constants really shown

OH + O2- between 0.1 and 1 ms after beam-off, in /M/s, from the reaction log and the molecule numbers, assuming well-mixed
molecules; ± is the counting error. Nominal: 1.07e10 (UhdrExample), 8.0e9 (Tonneau2025).

| Set, 21 % O2 | Gy/s | Full, first study | Full | Fast |
|---|---|---|---|---|
| UhdrExample | 1 | 1.2e9 | 1.02e10 ± 0.07e10 | 1.00e10 ± 0.06e10 |
| UhdrExample | 1e3 | 4.7e9 | 1.12e10 ± 0.02e10 | 1.06e10 ± 0.02e10 |
| UhdrExample | 1e6 | 4.4e9 | 1.13e10 ± 0.02e10 | 1.08e10 ± 0.02e10 |
| Tonneau2025 | 1 | 1.2e9 | 8.8e9 ± 0.5e9 | 8.3e9 ± 0.5e9 |
| Tonneau2025 | 1e3 | 3.6e9 | 8.0e9 ± 0.1e9 | 7.8e9 ± 0.1e9 |
| Tonneau2025 | 1e6 | 3.5e9 | 8.1e9 ± 0.1e9 | 8.2e9 ± 0.1e9 |

Both modes are now within about 10 % of the nominal rate, so the full mode is a usable reference. With UhdrExample at 1e3 and
1e6 Gy/s the full mode is about 5 % faster than the fast mode; the cause was not looked for.

## Dose rate (exploratory)

Not planned before the runs, and at 0.1 Gy only: a reason to run the 1 Gy study, not a result. H2O2 at 1 ms relative to 1 Gy/s,
paired by repeat, 95 % interval:

| Set | O2 | Gy/s | Full | Fast | Mean of both |
|---|---|---|---|---|---|
| UhdrExample | 21 % | 1e3 | 1.009 ± 0.024 | 0.981 ± 0.029 | 0.995 ± 0.019 |
| UhdrExample | 21 % | 1e6 | 1.022 ± 0.030 | 0.995 ± 0.021 | 1.009 ± 0.021 |
| Tonneau2025 | 21 % | 1e3 | 0.947 ± 0.026 | 0.931 ± 0.017 | 0.939 ± 0.016 |
| Tonneau2025 | 21 % | 1e6 | 0.957 ± 0.024 | 0.939 ± 0.025 | 0.948 ± 0.016 |
| UhdrExample | 0 % | 1e6 | 0.785 ± 0.027 | 0.798 ± 0.026 | 0.792 ± 0.022 |

With 21 % O2, H2O2 falls by about 5 % with Tonneau2025 and shows no clear change with UhdrExample.

## Run time

Mean wall time per run in minutes, several runs at once:

| Case | Full, 21-19 | Full, 21-23 | Fast, 21-19 | Fast, 21-23 |
|---|---|---|---|---|
| UhdrExample, 21 %, 1 Gy/s | 57 | 110 | 9 | 14 |
| UhdrExample, 21 %, 1e3 Gy/s | 13 | 20 | 3 | 4 |
| UhdrExample, 21 %, 1e6 Gy/s | 16 | 24 | 6 | 9 |
| UhdrExample, 0 %, 1 Gy/s | 15 | 28 | 7 | 14 |
| UhdrExample, 0 %, 1e6 Gy/s | 5 | 7 | 3 | 4 |
| Tonneau2025, 21 %, 1 Gy/s | 83 | 155 | 11 | 21 |
| Tonneau2025, 21 %, 1e3 Gy/s | 16 | 25 | 3 | 5 |
| Tonneau2025, 21 %, 1e6 Gy/s | 19 | 29 | 6 | 9 |

## Limits

- 0.1 Gy and pH 7 only. At 1 Gy there are more reactions between tracks, so the agreement must be checked there.
- The O2- + O2- check (`dis-*` in the first study) was not repeated. These runs have too few such reactions to test it
  (22 in all fast runs, 18 in all full runs).
- The rate constants assume well-mixed molecules, and pairs reflected by the walls are not in the pair probability.

## Sources

Analyses of the study, each with its stamp: `analysis/h2o2-fast-vs-full` (`fast_vs_full_analysis.py`), `analysis/effective-rates`
(`fast_vs_full_rates.py`) and `analysis/h2o2-dose-rate` (`fast_vs_full_dose_rate.py`); scripts in
`examples/dose-rate-study/studies`. Run times: `stamp.json` of each run. First-study values: its report.
