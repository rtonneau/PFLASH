# Analysis plan: post-beam behaviour versus accumulated dose (2026-12-06)

Replaces "Ticket 3: analysis and report" of `2026-12-04-dose-rate-stops-1us.md` for Study
`2026-12-04__dose-rate-stops-1us`. Decided in a grilling session on 2026-12-06. Terms
(**Beam stop**, **Post-beam window**, **Stop series**, **Active energy**) are in `CONTEXT.md`.

## Data available

- 7 dose rates (1 to 1e6 Gy/s) x 20 beam stops (k = 28, 56, ..., 560 tracks, about 0.05 to 1 Gy)
  x **5 realizations** (plan r3; the "20 realizations" in the older plan text was revision r1).
  700 runs, all succeeded, synced from SPHY-21-19 (424) and SPHY-21-23 (276), data-checked.
- Each run: k tracks, then a 1 us **Post-beam window**. The windows are not chained: each stop is
  its own run. A **Stop series** (one rate, one realization) shares the same tracks in the same order.
- Per run: `species_age.csv` (total counts, 1 ps to 1 us after the last track, 50 points/decade,
  16 species), `species.csv` (common grid), `reactions.csv` (every reaction, source track and
  mixed flag of both reactants), `activations.csv` (per-track activation time and deposit), `ledger.json`.
- Mean time between tracks: 1.8 ms at 1 Gy/s, 1.8 us at 1e3, 180 ns at 1e4, 1.8 ns at 1e6.

## Question

At a fixed dose rate, does the post-beam relaxation change as dose accumulates (0.05 to 1 Gy)?

Mechanisms, tested by regime:
- **1 to 1e3 Gy/s**: the window holds one fresh spur on a relaxed background. Only background
  build-up (H2O2, H2, H3O+/OH-, O2 and O2-derived species acting as scavengers) can change it.
- **1e4 to 1e6 Gy/s**: background build-up plus overlap of spurs still active in the window;
  the reaction-origin split separates them.

## Steps

1. **Nested-prefix gate.** For each rate and realization, compare the k-track run's `species.csv`
   with the 560-track run's at every common-grid time up to the k-track run's beam-off. Report
   bit-identical / max relative difference. If identical, each stop series is exact snapshots of
   one history; if not, the report states the stops are statistically paired only.
2. **Active energy** per run: sum of `activations.csv` `energyDepositEv` over the tracks activated
   in [beamOff - 1 us, beamOff]. At <= 1e3 Gy/s this is the last track.
3. **Observables** per run, per species (tables: all 16; figures and tests: e_aq-, OH, H, H2O2,
   H2, H3O+, O2, plus O2- / HO2 if their counts are large enough):
   - dN(age) = N(age) - N(1 ps), and dN(age) / E_active (per 100 eV), ages 1 ps to 1 us.
   - Curve shape dN(age) / dN(1 us).
   - Time integral of N over the window, 1 ps to 1 us, trapezoid in linear time on the age grid,
     divided by E_active (molecule ns per 100 eV).
   - G over total dose (as in `stops_analysis.py`), kept in the tables.
4. **Reaction origin** in the window (from `reactions.csv`, reactions with time > beam-off),
   three classes: within the last-1-us tracks only; last-1-us tracks x older products (including
   mixed molecules); older products only. Per stop: counts, share at 1 us, and cumulative count
   versus window age.
5. **Dose-trend test** (paired slope): per realization, linear fit of each tested quantity against
   the dose at the stop over the 20 stops; mean slope +- SE over the 5 realizations; t = mean/SE
   with 4 degrees of freedom. A dose dependence is called real when |t| > 2.78 (95 %) **and** the
   fitted change from 0.05 to 1 Gy exceeds 5 % of the 0.05 Gy value. Tested quantities (core
   species): dN/E_active at 10 ns, 100 ns, 1 us; time integral per E_active; share of each
   reaction class at 1 us.
6. **Check against the 1 Gy study** (appendix only): beam-on G(t) of the 560-track runs on the
   common grid versus `2026-12-01__dose-rate-phsp500-10um-1Gy`.
7. **More realizations**: decide after step 5 from the SE obtained (15 more realizations about
   1300 CPU-h); not part of this plan.

## Code

- New script `examples/dose-rate-study/studies/stops_postbeam.py` (leave `stops_analysis.py` as is),
  reusing `analyze.ratio_estimate` where it fits. Outputs (CSV): `prefix_check.csv`,
  `postbeam_window.csv` (rate, k, rep-mean, species, age, dN, dN/E_active, shape, n),
  `window_integral.csv`, `reaction_origin.csv`, `dose_trend.csv` (rate, quantity, species, age,
  slope, SE, t, relative change, verdict).
- Unit tests for the pure functions (active energy, integral, origin classes, slope test) in the
  style of `studies/test_study.py`.
- Plots in a separate script: per rate, dN/E_active(age) coloured by dose; slope verdict heat map
  (rate x species); reaction-class shares versus dose.
- Run through `g4-study analyze 2026-12-04__dose-rate-stops-1us stops-postbeam --from rate-1 ...
  --from rate-1e6 -- python ... {output}`.

## Report and close

`docs/dose-rate/dose-rate-stops-1us.md` with the few final figures (each with `study:` in its
manifest); `g4-study close --status done --report docs/dose-rate/dose-rate-stops-1us.md`;
`g4-study check`.
