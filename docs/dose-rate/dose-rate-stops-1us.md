# Post-beam relaxation versus accumulated dose: beam stops every 0.05 Gy, 1 µs after the stop

Study `2026-12-04__dose-rate-stops-1us` (data `${STUDIES_ROOT}/PFLASH/2026-12-04__dose-rate-stops-1us`,
machines SPHY-21-19 and SPHY-21-23). Analysis plan: `.claude/plans/2026-12-06-stops-1us-analysis.md`.
Terms (**Beam stop**, **Post-beam window**, **Stop series**, **Active energy**): `CONTEXT.md`.

**Question.** At a fixed dose rate, does the way the system relaxes after the beam stops change as
dose accumulates from about 0.05 to 1 Gy?

**Answer.** Yes from 1e3 Gy/s up, with a clear trend at 1e4 and 1e5 Gy/s: the later the stop, the
more e_aq⁻ and ·OH a fresh spur loses in its first microsecond and the more H2 it forms, and a
growing share of its reactions involves products left by earlier tracks. At 1 to 100 Gy/s no change
is detected, but those rates have little statistical power here (see Limits). At 1e6 Gy/s the
trend is strong but reflects how many spurs overlap in the window, not accumulated background.

## Setup

- 500 keV e⁻ phase-space tracks crossing a 4 µm reflecting water box whose front face is 10 µm deep
  in a 1 mm water phantom; IRT_syn, PureWater, pH 7, no O2; pristine Geant4 11.4.3.
- 7 dose rates (1, 10, 100, 1e3, 1e4, 1e5, 1e6 Gy/s) × 20 beam stops (k = 28, 56, ..., 560 tracks,
  0.05 to 1.0 Gy) × 5 realizations = 700 runs, all succeeded (424 on SPHY-21-19, 276 on SPHY-21-23,
  same packet library, executable and commit; each machine its own unpatched 11.4.3 Release build).
- Each run delivers k tracks, then a 1 µs **Post-beam window** with no new track. Stops are separate
  runs; the windows are not chained. The runs of one rate and realization (a **Stop series**) use
  the same tracks in the same order with the same seeds.
- Mean time between tracks: 1.8 ms at 1 Gy/s, 1.8 µs at 1e3, 180 ns at 1e4, 18 ns at 1e5,
  1.8 ns at 1e6 Gy/s. One track deposits a median of about 460 eV in the box.

## Method

Per run, from the last arrival's age grid (1 ps to 1 µs after the last track, 50 points per decade):

- **Active energy** E_active: the deposit of the tracks activated in the last 1 µs before
  beam-off: the last track alone up to 100 Gy/s, about 1.3 at 1e3, 6 at 1e4, 28 to 55 at 1e5 and all
  k tracks at 1e6 Gy/s (the 1e6 Gy/s beam lasts less than 1 µs for k ≲ 520).
- ΔN(age) = N(age) − N(1 ps) per 100 eV of active energy; the integral of ΔN over the window per
  100 eV of active energy. The integral of N itself is in the tables but not tested: it holds the
  inventory of earlier tracks and grows with dose by construction.
- Reactions in the window classed by the source track of each reactant: recent tracks only,
  recent × older products, older products only, and with a bulk (acid-base buffer) partner.
- Means over realizations: ratio estimator ΣΔN / ΣE_active with delta-method SE (a run whose last
  track deposited 17 eV made per-run ratios unusable as a mean).
- **Dose-trend test**, paired: per realization, a least-squares slope of the quantity against the
  dose at the stop over the 20 stops; mean slope ± SE over the 5 realizations; a change is called
  when |t| > 2.78 (95 %, 4 d.o.f.) and the fitted change over 0.05 → 1 Gy exceeds 5 %. Tested for
  e_aq⁻, ·OH, H·, H2, H2O2, H3O⁺, O2, O2⁻, HO2· at 10 ns, 100 ns, 1 µs, the window integral, and the
  share of each reaction class at 1 µs: 294 tests.

## Results

![Post-beam change at 1 µs per 100 eV of active energy versus dose at the stop](dose-rate-stops-1us/dne_vs_dose.png)

![t of the paired dose slope, rate × quantity](dose-rate-stops-1us/trend_t.png)

![Origin of the window reactions versus dose](dose-rate-stops-1us/reaction_origin.png)

ΔN at 1 µs per 100 eV of active energy, first stop (0.05 Gy) → last stop (1 Gy), t of the dose slope
(* = change by the criterion), and the share of window reactions involving older products:

| Rate (Gy/s) | Active tracks (k=28 / 560) | e_aq⁻ | ·OH | H2 | Older products involved |
|---|---|---|---|---|---|
| 1 | 1 / 1 | −1.32 → −1.19 (t 0.6) | −2.16 → −2.77 (t 0.0) | 0.26 → 0.15 (t −3.9*) | 0.00 → 0.00 |
| 10 | 1 / 1 | −1.21 → −1.50 (t 1.0) | −2.85 → −2.42 (t 2.0) | 0.14 → 0.23 (t −1.0) | 0.00 → 0.03 |
| 100 | 1 / 1 | −1.41 → −1.81 (t 1.0) | −2.04 → −2.62 (t 1.0) | 0.37 → 0.15 (t −1.2) | 0.00 → 0.11 |
| 1e3 | 1.4 / 1.2 | −1.04 → −2.79 (t −5.2*) | −1.66 → −3.36 (t −6.2*) | 0.05 → 0.37 (t 3.8*) | 0.00 → 0.29 |
| 1e4 | 5.2 / 5.8 | −0.52 → −3.02 (t −5.9*) | −0.73 → −2.46 (t −4.4*) | 0.09 → 0.70 (t 6.7*) | 0.17 → 0.55 |
| 1e5 | 28 / 55 | −0.17 → −0.61 (t −21.9*) | −0.19 → −0.37 (t −9.0*) | 0.02 → 0.10 (t 15.0*) | 0.00 → 0.53 |
| 1e6 | 28 / 548 | −0.46 → −0.17 (t 9.9*) | −0.42 → −0.12 (t 13.2*) | 0.07 → 0.03 (t −7.2*) | 0.00 → 0.01 |

Tests called "change" per rate (of 27 ΔN tests, 9 integral tests, 6 reaction-share tests):
1 Gy/s 2/1/0, 10 Gy/s 0/0/0, 100 Gy/s 1/0/0, 1e3 Gy/s 4/4/1, 1e4 Gy/s 4/4/3, 1e5 Gy/s 10/6/2,
1e6 Gy/s 17/6/2.

Reading by regime:

- **1e3 to 1e5 Gy/s: background build-up.** The fresh spurs lose more e_aq⁻ and ·OH per unit
  energy, and form more H2, as dose accumulates; at the same time the share of window reactions
  involving products of earlier tracks grows from 0 to 30 % (1e3) and to about 55 % (1e4, 1e5).
  Products left by earlier tracks act as scavengers of the fresh radicals. The effect is strongest
  at 1e5 Gy/s (t −22 for e_aq⁻ at 1 µs), where earlier spurs are recent enough to still hold radicals.
- **1e6 Gy/s: overlap, reported, not separated.** The beam lasts less than 1 µs, so every track is
  still active in the window and E_active is the whole dose. The trend (less loss per unit energy
  at later stops) mixes accumulated dose with the number and age spread of overlapping spurs: at a
  late stop most of the active energy sits in spurs that have already relaxed. It is a dose-rate
  (overlap) effect as much as a dose effect, and this design cannot tell them apart.
- **1 to 100 Gy/s: no change detected.** Window reactions stay almost all within the last track
  (older products ≤ 11 % at 100 Gy/s and 1 Gy). The isolated passes (H2 at 1 Gy/s, t −3.9; H2 at
  10 ns at 100 Gy/s) are consistent with chance: 294 tests at 95 % give about 15 false calls.

## Limits

- **Low dose rates have little power.** Up to 100 Gy/s the window holds one track: a median 460 eV,
  a few tens of molecules, 4 to 30 reactions; 5 runs per rate have a last track below 100 eV. Each
  stop's window comes from a different single track, so track-to-track variation dominates and
  5 realizations cannot detect a change of a few tens of per cent. "No change detected" is not
  "no change".
- **Stops are statistically paired, not exact snapshots.** The nested-prefix check failed: only
  29 of 665 shorter runs reproduce the 560-track run's counts exactly up to their beam-off (the
  28-track run of 1e6 Gy/s realization 0 first differs at 44.7 ns by one H2O2). Each stop is "the
  same tracks with the same arrival times", not "this history if the beam had stopped here". The
  paired slope test needs only the former.
- 5 realizations (plan r3), not the 20 of the first plan revision.
- Many tests (294) without multiple-comparison correction; the verdicts are screening, the trends
  at 1e3 to 1e5 Gy/s are consistent across species, ages and the reaction split.

## Appendix: check against the 1 Gy study

![Beam-off G of the 560-track runs against the 1 Gy study](dose-rate-stops-1us/beamoff_check.png)

The 560-track runs (about 1 Gy) reproduce the beam-off G of `2026-12-01__dose-rate-phsp500-10um-1Gy`
(1 Gy dose cutoff, 20 realizations) at every rate to within about 2 % (largest gap: H2O2 at
1 Gy/s, 0.69 against 0.68).

## Reproduce

```
g4-study analyze 2026-12-04__dose-rate-stops-1us stops-postbeam --from rate-1 ... --from rate-1e6 -- \
    python examples/dose-rate-study/studies/stops_postbeam.py --runs-dir <runs>/rate-1 ... --out {output}
g4-study analyze 2026-12-04__dose-rate-stops-1us stops-postbeam-figures --from rate-1 ... --from rate-1e6 \
    --input <1 Gy study>/analysis/pulse/output/paired_beamoff.csv -- \
    python examples/dose-rate-study/studies/stops_postbeam_plots.py \
    --analysis <study>/analysis/stops-postbeam/output --runs-dir <runs>/rate-1 ... \
    --ref-beamoff <paired_beamoff.csv> --out {output}
```

Unit tests: `python -m unittest test_stops_postbeam` in `examples/dose-rate-study/studies`.
