# Study plan: dose-rate sweep, 250 keV e-, pristine vs patch-2 Geant4 (2026-11-26)

Status: draft r2 (5 reps, steady-state stop on), waiting for approval. Run plan JSON: `.scratch/plan-dose-rate-250keV.json`.

## Question

How do the time evolution of the G-values and of the absolute species counts, and the per-track
species production, change with the dose rate (1, 100, 1e3, 1e4, 1e5 Gy/s) when a 4 um
reflecting water box is irradiated by a continuous 250 keV electron beam up to 1 Gy, and does
patch 2 (source contacts) change any of it compared with pristine Geant4 11.4.3?

Slug: `dose-rate-250keV-stock-vs-p2`. Report: `docs/dose-rate/dose-rate-250keV.md`.

## Setup (reused, not new code)

- `examples/dose-rate-study`: `capture` + `history` in `doseCutoff` mode (ADR 0011), PureWater
  network with pH 7 buffer, IRT_syn, no meso stage, `halfBoxUm = 2`.
- Dose: 1 Gy at every rate. "Max 1 s" binds only at 1 Gy/s, where 1 Gy takes exactly 1 s of beam,
  so no extra time cap is needed (beam-off 1 s, 10 ms, 1 ms, 100 us, 10 us).
- "Pulse" = one track arrival (packet), as in the pulse-by-pulse study: `species_age.csv`
  (`ageGridPointsPerDecade = 20`) + `reactions.csv` (per-track reaction log). No beam pulse
  structure (out of scope, CLAUDE.md).
- Steady-state stop **on** (`steadyStateWindow = 50`, tolerance 5 %, as in the 500 keV study): a run may
  stop before 1 Gy; its later common-grid rows are flagged `extrapolated` and the report says so.
- Snapshots off (cost; they change the random stream).
- Kernels: `stock` = `${G4_ROOT}` (marked, patchSet null); `p2` = patch 2 only. The marked p2
  build lives in `.scratch/kernels/p2/install`; copy it to
  `${DEV_DIR}/GEANT4/geant4-v11.4.3-p2-install` and re-mark (matches ADR 0013's future kernel).
- Pairing: one capture library (physics only, the patch touches chemistry only) and identical
  configs (chemistry seed, source seed, firstPacket) on both kernels, so the kernel difference is
  a paired comparison.
- Parallelism: `history` is single-threaded; "6 to 10 threads" = 8 concurrent processes
  (`maxProcesses 8`, orket throttles).

## Tickets

1. **Kernels and builds.** Copy + `g4-study mark` the p2 install. Build `history`/`capture`
   twice, RelWithDebInfo: `build-stock/` (expect `DRS_HAS_SOURCE_ACTIVATION` off,
   `sourceActivation false` in the ledger) and `build-p2/` (on). ctest both.
2. **Spike (scratch, `.scratch/tests/`).** Small 250 keV library (200 packets); one history per
   rate on p2 with a 45 min cap; `spike_report.py` → full-cost estimates for 1 Gy/s and 1e5 Gy/s
   (the two `unknown` / guessed rows) and peak memory at 1e5. Library size check: tracks per Gy.
   If the total exceeds ~30 h at 8 processes, stop and come back with fewer reps.
3. **Open the Study + library.** `g4-study new`, save plan r1. 8 capture parts x 250 packets
   (distinct seeds) as Study runs `library`, `merge_libraries.py` through `g4-study analyze`.
4. **Production.** `make_configs.py` with one plan dir per rate (5 realizations,
   steady-state window 50, `ageGridPointsPerDecade 20`), then per rate and kernel
   `run_study.ps1 -Plan <rate>/plan.json -History build-<k>/history.exe -Geant4Bin <k bin>
   -Study <id> -RunSet <k>-<rate> -Orket -WallTimeCapS 0`. Ends once queued.
5. **Sync + analysis code.** Ask before `g4-study sync`. Promote `pulse_analysis.py`,
   `rx_analysis.py` and the per-track figure script from `.scratch/deck-20261117/` into
   `examples/dose-rate-study/studies/` (with tests), and add to `analyze.py` an N(t) table
   (mean count +- SE per time, species, rate, kernel) and a paired kernel-difference table
   (dG, dN, z per species, time and rate).
6. **Analyze + report + close.** `g4-study analyze` runs: `gvalues` (G_cum/G_final(t)),
   `counts` (N(t)), `pertrack` (per-track G(tau), own/older/newer losses vs rate and dose
   delivered), `kernel-diff`. Report `docs/dose-rate/dose-rate-250keV.md` with a few figures
   (manifest `study:`). Compare with the 500 keV study at the shared rates (100, 1e3, 1e4).
   `g4-study close --status done --report ...`; verification `g4-study check`.

## Cost (to be refined by ticket 2)

Per-run estimates scaled from the 500 keV study (`docs/dose-rate/dose-rate-study.md`, about
470 instead of 600 tracks per Gy at 250 keV, denser tracks). 50 histories, about 3.4e5 s summed
(less if the steady-state stop fires), about 12 h wall at 8 processes, peak memory per process ~0.3 GB (1e5 Gy/s unknown).

## Risks

- 1e5 Gy/s is new for a 1 Gy run (the patch-2 study went to 1e8 only at 0.1 Gy): cost and memory
  may grow with live molecules; the spike decides.
- The previous patch-2 study found no contact at >= 1e4 Gy/s (0.1 Gy); a null kernel result is a
  likely outcome and is reported as such (z-scores, not a claim of equality).
