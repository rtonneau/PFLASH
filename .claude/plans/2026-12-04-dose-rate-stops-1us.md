# Study plan: dose-rate sweep with beam stops every 0.05 Gy and 1 us of post-beam chemistry (2026-12-04)

Study `2026-12-04__dose-rate-stops-1us` (slug `dose-rate-stops-1us`), report
`docs/dose-rate/dose-rate-stops-1us.md`. Built on `2026-12-01__dose-rate-phsp500-10um-1Gy`
(same geometry, physics, chemistry and paired-realization design); one code change in
`examples/dose-rate-study` (`history`) is needed first.

## Question

How do pure-water radiolysis G-values evolve during the 1 us after the beam stops, as a function
of the dose delivered before the stop (every 28 tracks, about 0.05 Gy, up to about 1 Gy) and of the
dose rate (1 to 1e6 Gy/s), when 500 keV e- phase-space tracks cross a 4 um reflecting water box
whose front face is 10 um deep in a 1 mm water phantom (IRT_syn PureWater, pH 7, no O2, pristine
Geant4 11.4.3), every rate and every stop consuming the same tracks in the same order?

## User decisions (2026-12-04)

- The 1 us is a **post-beam relaxation**: the beam stops after k tracks, then the chemistry runs
  for 1 us after the last track's activation.
- **Stops up to 1 Gy, 20 stops.** Read as equal spacing: k = 28, 56, ..., 560 tracks (one track
  of this library deposits on average 718 eV, 1.8 mGy, so a stop every about 0.05 Gy; 560 tracks
  about 1.0 Gy). A history cannot branch, so each stop is its own run.
- **20 realizations per rate**, the same 7 rates: 1, 10, 100, 1e3, 1e4, 1e5, 1e6 Gy/s.
- **New capture**, same setup as the 10 um library (record_10um.mac), new seed 20261204.

## Design

- Realization r of every rate and every stop uses block r of the library (560 packets) and the same
  chemistry and source seeds (base + r). Arrival times differ between rates only by the 1/rate
  scale; the run to stop k uses the first k arrivals of the run to stop 560.
- Nested-prefix property (to check, not assumed): without snapshots the record grids should not
  change the stepping, so the run to stop k should reproduce the first k arrivals of the run to
  stop 2k bit for bit. If it holds, each stop is exactly "this history if the beam stopped here";
  if not, the stops are still paired statistically (same tracks, same arrival times).
- Normalisation: G by the energy actually deposited up to the stop (tracks vary, so the dose at a
  stop varies by a few per cent around k x 1.8 mGy; the ledger records it).
- Note for the reading: at rates of 1e3 Gy/s and below the tracks are 1.8 us or more apart, so the
  post-beam change is mostly the last track's own spur chemistry, diluted by 1/k in G; the
  absolute post-beam change per species (Delta N) is reported beside G.

## Ticket 1: `history` track-count stop and post-beam relaxation (code, scratch tests only)

In `examples/dose-rate-study` (doseCutoff mode, `include/HistoryConfig.hh`, `src/HistoryConfig.cc`,
`src/ArrivalSchedule.cc`, `src/TimeGrid.cc`, `src/HistoryMain.cc`, `src/ActivationObserver.cc`):

1. `trackCount = K` (exclusive with `doseGy`): the beam stops after exactly K arrivals (box-hitting
   packets) at the configured rate. Ledger: `trackCount`, the dose reached, no overshoot check.
2. `postBeamNs = T` (default 0 = today's behaviour): the chemistry end is beam-off + T. The common
   grid continues to the end; the energy checks hold at beam-off and at the end. `postBeamNs > 0`
   requires `steadyStateWindow = 0`.
3. `ageGridArrivals = all | last` (default `all`): `last` writes only the age grid of the last
   arrival, i.e. the post-beam grid from 1 ps to 1 us after it. Needed for disk: with `all` at 50
   points per decade a 1 Gy run wrote 180 to 540 MB of `species_age.csv`; 2800 runs would not fit.
4. `commonGridPointsPerDecade` (default 10, 1..100) for the absolute grid.
5. `make_configs.py --stops 28,56,...` (or `stopTracks` in the study JSON) with `--paired-blocks`:
   one config per rate, stop and realization, ids `r<rate>_k<k>_<rep>`, block size = the largest
   stop; orket priority by realization first, then stop, then rate (complete paired sets land early).
6. Tests: HistoryConfig (new keys, exclusions), ArrivalSchedule (count stop), TimeGrid (post-beam
   end), make_configs unit tests, a ctest `HistoryTrackCountPostBeam` (5 tracks at 1e4 Gy/s,
   100 ns post-beam, `ageGridArrivals last`), `ledger.json` checks pass. README section updated.
7. Rebuild `build-stock` (RelWithDebInfo, pristine 11.4.3 `G4_ROOT`, already marked).

## Ticket 2: Study runs

Load `/g4-study` first. `g4-study new dose-rate-stops-1us --question "..." --report
docs/dose-rate/dose-rate-stops-1us.md`, then save the approved Run plan below (r1).

1. `phsp` (Study run): `phase-space-source` `phsp-record` with a copy of `record_10um.mac`, seed
   20261204, 3e6 primaries, 16 threads (about 10 min, about 22.7k histories).
2. `packets` (Study run): `phsp-replay --physics option2`, `/phsp/packets/output lib`, base seed
   20261204 (about 5 min). `capture-check` OK; the library must hold 20 blocks of 560 non-empty
   packets (11,200, about half of it).
3. Configs: `make_configs.py --paired-blocks --absolute-library --stops 28,56,...,560`, study JSON
   `examples/dose-rate-study/studies/study_stops_1us.json`: rates above, 20 realizations, halfBoxUm 2,
   worldHalfSideUm 3, steadyStateWindow 0, postBeamNs 1000, ageGridArrivals last,
   ageGridPointsPerDecade 50, commonGridPointsPerDecade 20, no snapshots, seeds 41200 + r and
   4120000 + r.
4. Scratch timing and prefix check (`.scratch/tests/2026-12-04__dose-rate-stops-1us/`): realization 0
   at stops 28, 56 and 560 for rates 1 and 1e6 Gy/s. Gives the cost per stop (the estimates below
   are scaled from the 1 Gy study) and the nested-prefix answer. If the full plan would take more
   than 4 days, stop and report before submitting.
5. Submit all runs to orket (`run_study.ps1 -Study -Orket`, or `g4-study submit`), 18 at once
   (20 logical cores). Optional: realizations 14 to 19 on sphy-21-23 as in the 1 Gy study (+4 slots).
6. Sync (after asking), rerun failures with `--rerun`.

## Ticket 3: analysis and report

> Superseded by `.claude/plans/2026-12-06-stops-1us-analysis.md` (grilling session 2026-12-06).

`g4-study analyze` with a new `studies/stops_analysis.py` (+ plots):

- Post-beam G(t) and Delta N(t) versus time since the last track (1 ps to 1 us, 50 points per decade),
  per rate and stop, mean +- SE over the 20 realizations.
- G at 1 us after the stop versus the dose at the stop, per rate (20 points per curve); the same at
  a few post-beam times (1 ns, 10 ns, 100 ns).
- G(t) during the beam on the common grid from the 560-track runs, compared with the 1 Gy study.
- Nested-prefix check result.
Report `docs/dose-rate/dose-rate-stops-1us.md` with the few final figures; `g4-study close
--status done --report ...`; `g4-study check`.

## Cost

Per realization and rate, the 20 stops sum to 5880 tracks, 10.5 times a 1 Gy run. The 1 Gy study's
median run took 0.65 h (10 Gy/s) to 1.5 h (1 Gy/s), with snapshots on. Scaled linearly:
about 1700 CPU-h for 2800 runs; less if later tracks cost more than early ones (then the short
stops are cheap), so 1200 to 1700 CPU-h. At 18 at once: about 3 to 4 days; with the remote
machine about 2.5 to 3.5 days. Disk: small (about 1 to 5 MB per run with `ageGridArrivals last`),
under 15 GB.

Cheaper variants if the timing run confirms the high end: 10 realizations (half), or 10 stops
(56, 112, ..., 560: about 5.5x a 1 Gy run per realization, half the cost again).

## Pre-authorised by approval

Ticket 1 code and tests, the scratch runs, the Study runs of the plan, sync, analysis. No commit
or push.
