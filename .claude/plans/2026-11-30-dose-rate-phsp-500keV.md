# Study plan: dose-rate sweep from a 500 keV phase space, 0.5 Gy, pristine Geant4 (2026-11-30)

Copy kept in the repo as `.claude/plans/2026-11-30-dose-rate-phsp-500keV.md` (written right after approval).

## Context

The user wants the dose-rate comparison of the earlier 500 keV studies (2026-11-15 dose-rate study,
2026-11-16 pulse-by-pulse: Poisson single-track arrivals into one shared IRT_syn chemistry in a
4 um reflecting water box, PureWater, pH 7, no O2), but with tracks taken from the
`phase-space-source` example (500 keV e- broad beam, 4 um cube at 1 mm depth in a 5 mm phantom)
on **pristine Geant4 11.4.3** (`${G4_ROOT}`, no patch). Rates 1, 100, 1e3, 1e4, 1e5, 1e6 Gy/s,
0.5 Gy each. Every run consumes the same phase-space file in the same order. Deadline 09:00
(it is 21:00): compare beam-off yields, total species production over the irradiation,
per-track ("pulse") G and pulse-by-pulse evolution, fine time grid after each track, and 3D
species positions for movies.

User decisions (asked 21:00): **paired blocks** (realization r of every rate consumes the same
block of tracks, same order, same arrival seed; realizations use consecutive blocks), **4 um cube
at 1 mm depth**, **50 age-grid points per decade + 10 snapshot frames per decade**,
**G4EmDNAPhysics_option2** for the packet conversion (as the earlier capture).

Gap found: `phsp-replay` gives each history its own chemistry (no superposition); the
superposition engine is `examples/dose-rate-study` `history` (doseCutoff), which reads
**precursor packets** (H2O*/H2O+/H2O-/e_aq at 1 ps, `PrecursorPacket.hh`). So: turn each
phase-space history into a packet, then run `history` unchanged.

## Changes

### 1. `phsp-replay` packet export (examples/phase-space-source)

- New PreInit command `/phsp/packets/output <dir>`: requires chemistry on and
  `--physics option2` (else FatalException before any event), so the packet tag
  `drs1_geant4-11.4.3_G4EmDNAPhysics_option2_PureWater_pH7_IRT_syn_age1ps` is truthful and
  `history` loads the packets unchanged.
- `ReplayTimeStepAction::StartProcessing`: in packet mode, read the 1 ps delayed lists of
  `G4ITTrackHolder` exactly as `drs::CaptureRecorder::CaptureAtChemistryStart`
  (`examples/dose-rate-study/src/CaptureRecorder.cc:160-232`: one delayed time = 1 ps, molecule
  state, keep molecules strictly in the box), then `G4Scheduler::Instance()->Stop()` (no chemistry
  steps: cost = physics only).
- Energy ledger per history: primary = sum of record kinetic energies, deposit = existing in-box
  deposit, escaped = kinetic energy of tracks killed when leaving the box (stepping action).
  `PrecursorPacket::Validate` enforces |deposit + escaped - primary| <= 1e-3 eV + 1e-6 primary.
- Histories with no precursor in the box: no packet, listed as `skippedEmptyEvents` (seed,
  deposit) in `capture.json`, as `capture` does (they count as 0 eV in `history`'s rates).
- `main()` writes, in global-index order: `packet-NNNNN.txt`, `library.csv`, `capture.json`
  (format `drs-capture-summary` v1, `captureHalfSide_nm` = box side / 2) and `phsp-packets.csv`
  (packetIndex -> globalIndex, fileId, historyIndex, stage1EventId, boxIx, boxIy, recordCount,
  stage1/stage2 deposit, molecule count). `physicsSeed` = per-history seed masked to 63 bits.
- Copied (example convention, include paths adjusted, namespace `drs` kept):
  `PrecursorPacket.{hh,cc}`, `CaptureLibrary.{hh,cc}` and the tag constants of
  `DrsPhysicsTag.hh` from `examples/dose-rate-study`.
- CTest `ReplayPackets`: `RecordSmoke` file -> packets; reload with `LoadPacketLibrary` +
  `ReadCaptureSummary`; packets + skipped = histories; per history the packet molecule count equals
  the pre-chemical sum of `Histories.csv` (ionised + excited + attached + e_aq); all molecules in
  the box. README section "Packet export".

### 2. dose-rate-study tooling (no change to `history`)

- `studies/make_configs.py --paired-blocks`: realization r starts at `firstPacket` = end of block
  r-1 (block = packets needed to reach 0.5 Gy, computed from `library.csv`, so blocks are
  consecutive and disjoint); `sourceSeed = base + r` and `chemistrySeed = base + r` shared by all
  rates (same arrivals up to the 1/rate scale); each run gets `priority` (realization 0 highest).
  Unit test in `studies/test_study.py`.
- `studies/run_study.ps1`: pass `--priority` to `g4-study submit-run` when the plan gives one.
- Config per run: doseCutoff, `doseGy 0.5`, `halfBoxUm 2`, `worldHalfSideUm 3`,
  `steadyStateWindow 0` (no early stop), `ageGridPointsPerDecade 50`, `snapshots true`,
  `snapshotsPerDecade 10`, `progressIntervalS 60`, absolute `libraryDir` (the Study's packet run).
- Rebuild `build-stock/` (stock kernel, `sourceActivation false`) and run its ctest.

### 3. Analysis (dose-rate-study/studies, run through `g4-study analyze`)

- `analyze.py` (existing): G_cum / G_final(t) mean +- SE per rate on the common grid, G at
  beam-off.
- New `phsp_study_analysis.py` (+ tests on a tiny synthetic run): per rate and realization,
  (a) N(t) and beam-off counts/G, paired differences between rates per realization;
  (b) **production / consumption per species over the whole irradiation** from `reactions.csv`
  plus each track's initial yield (first age point minus the pre-arrival count), with the balance
  check N(beam-off) = produced - consumed; (c) **per-track (pulse) G(tau)** with the
  `docs/dose-rate-pulse-study/methods.md` estimators (ported from
  `.scratch/deck-20261117/pulse_analysis.py`, `rx_analysis.py`: box-count G_k(tau) and the
  reaction-log "own / other tracks destroyed" split); (d) **pulse-by-pulse** G at 1 ns, 10 ns,
  100 ns, 1 us vs track index / dose already delivered, per rate.
- Movies: `scripts/movie.py snapshots.h5` for realization 0 of each rate (mp4 if ffmpeg, else gif).
- Report `docs/dose-rate/dose-rate-phsp-500keV.md` with a few figures (manifest `study:`).

## Run plan (Study `2026-11-30__dose-rate-phsp-500keV`, order `together`, maxProcesses 16)

| case | purpose | runSet | params | mode | reps | estimate |
|---|---|---|---|---|---|---|
| phsp | stage-1 phase space | phsp | 500 keV e-, 4 um box @ 1 mm, P 50 um, 1.2e6 primaries (~12k histories), seed 20261130 | 1 process x 16 threads | 1 | 5 min |
| packets | histories -> 1 ps packets | packets | option2, base seed 20261130, all histories | 1 process x 16 threads | 1 | 10 min |
| rate-1 .. rate-1e6 (6 cases) | dose-rate sweep, 0.5 Gy | rate-<r> | rate; firstPacket, seeds per realization | parallel x16 (shared cap) | 16 each | 0.5-1.5 h per run solo (1 Gy/s and 1e6 slowest; 1e6 unknown) |

Kernel: pristine `${G4_ROOT}` (11.4.3, already marked, patchSet null). Cost basis: the finished
250 keV stock runs (1 Gy, ~460 tracks: 3.2k-7.9k s per run); here ~230 tracks of ~870 eV.
16 reps x 6 rates is an upper bound: runs go in realization order (priority), and with 16
processes on 10 cores about 12-13 complete realizations are expected by 07:45. **Per user: leftovers are NOT cancelled; rate-1e4 and rate-1e5 get 8 extra lowest-priority reps (24).** (Superseded: at 07:45 the
unfinished runs are cancelled**; only realizations complete at every rate enter paired tables
(all finished runs enter per-rate means). Production should start around 00:00.

Pre-authorised by approving this plan (the user is away overnight): the scratch smoke runs, the
Study runs of this table, `g4-study sync` at about 07:45, the `g4-study analyze` runs and the
report. No commit or push (index row and code stay uncommitted for the user).

## Schedule

1. 21:15-23:00 implement 1 + 2, build both examples, ctest.
2. 23:00-23:45 scratch smoke (`.scratch/tests/2026-11-30__dose-rate-phsp-500keV/`): small record,
   packets, `history` at 0.02 Gy at 1 and 1e6 Gy/s with snapshots + 50/decade; check ledger checks,
   `capture-check`, timing, memory, file sizes.
3. 23:45-00:15 Study runs `phsp`, `packets`; configs; submit all rate runs to orket.
4. 00:15-07:45 production; meanwhile write and test the analysis on the smoke and first finished runs.
5. 07:45-09:00 cancel leftovers, sync, analyze, movies, report, `g4-study check`.

## Verification

- `ctest` in `examples/phase-space-source/build` (all, including new `ReplayPackets`) and
  `examples/dose-rate-study/build-stock`; `python -m unittest discover -s examples/dose-rate-study/studies`.
- `capture-check <lib> --box-half-side-nm 2000` on the Study library.
- Each `history` ledger: `checks.allPassed true`, `final_Gy` within one track of 0.5, same
  `firstPacket`/`lastPacket` across rates for a realization (pairing check in the analysis).
- Analysis: production - consumption = N(beam-off) per species and run; G at 1 ps identical
  across rates per realization (same packets).
- `g4-study check` -> `index consistent`.
