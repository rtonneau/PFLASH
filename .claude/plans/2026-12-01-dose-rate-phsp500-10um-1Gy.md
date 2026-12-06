# Study plan: dose-rate sweep, 500 keV phase space, box at 10 um, 1 Gy, two machines (2026-12-01)

Study `2026-12-01__dose-rate-phsp500-10um-1Gy`. Built on `2026-11-30__dose-rate-phsp-500keV`
(same pipeline, no code change); the next Study adds O2 on top of this one.

## User decisions (22:40)

- Chemistry boundary: **reflecting 4 um box**, as the UHDR example's chemistry
  (`BoundedBrownianAction` / `G4ChemReboundTransportation`). The UHDR periodic boundary acts on
  physics-stage electrons only. Geant4 has no periodic chemistry transport.
- Physics for the packets: **G4EmDNAPhysics_option2** constructor (Auger and DNAFast on), as before.
- Box: 1 mm water cube phantom, **front face at 10 um** (box 10-14 um deep, centre 12 um).
- Second machine: **submit on sphy-21-23 over ssh**.

## Pipeline (local unless stated)

1. `phsp-record` (Study run `phsp`): new macro `examples/phase-space-source/macros/record_10um.mac`:
   phantomSide 1 mm, depth 12 um, boxSide 4 um, shell 1 um, pitch 50 um, beam 500 keV e- +z from
   z = -0.5 mm uniform over one 50 um cell, 3e6 primaries, seed 20261201, 16 threads (~20k histories).
2. `phsp-replay --physics option2` + `/phsp/packets/output lib` (Study run `packets`), base seed 20261201.
3. `make_configs.py --paired-blocks --snapshots --absolute-library`: rates 1, 10, 100, 1e3, 1e4,
   1e5, 1e6 Gy/s, 20 realizations, doseGy 1, halfBoxUm 2, worldHalfSideUm 3, steadyStateWindow 0,
   ageGridPointsPerDecade 50, snapshotsPerDecade 10. Realization r of every rate = block r of the
   library, same seeds; priority by realization.
4. Scratch check before production: one `history` at 0.02 Gy on the Study library (checks pass).
5. Local: `run_study.ps1 -Study -Orket` for realizations 0-13 of every rate (98 runs, 16 at once).
6. Remote sphy-21-23 (over ssh), realizations 14-19 (42 runs, 8 at once):
   - `git pull --ff-only` of `~/dotfiles` (current g4-study wrapper);
   - user env `STUDIES_ROOT = C:\Users\rtonneau\DATA\GEANT4-STUDIES`; `g4-study orket-profile`
     and `orketctl simulator register` of the `g4-study` simulator;
   - `g4-study mark` of its Geant4 11.4.3 install (pristine, built from the release zip);
   - a git worktree of PFLASH at the local commit plus the local diff (via a git bundle, no push),
     with the local `history.exe` build (+ HDF5 DLLs) copied into it, so stamps carry the right
     code; the remote's own Geant4 DLLs are used (their compiled-in data path is valid there);
   - library + configs copied; the same Study id and plan saved there; a remote smoke run first;
   - after the runs: remote `g4-study sync`, then the stamped run folders are copied back into the
     local Study (stamps keep `machine = sphy-21-23`).
7. At ~08:45: sync both machines; unfinished runs are left running (not cancelled) unless told
   otherwise; only realizations complete at every rate enter the paired tables.

## As executed (23:06)

- phsp/r001: 22,675 histories, 706 eV per history, 610 s. packets/r001: 22,227 packets
  (448 empty), stage-2 vs stage-1 deposit z = -0.37; `capture-check` OK.
- Configs: `${STUDIES_ROOT}/PFLASH/<study>/configs/rate-<r>/`, inputs
  `examples/dose-rate-study/studies/study_phsp10um_1Gy_<r>.json` (seeds 40100 + r, 4010100 + r).
  The rate-1e6 ids were renamed `r1e+06_*` -> `r1e6_*` in its plan.json (g4-study rejects `+`).
- Remote: `orketctl simulator register` is admin-only from a terminal, so `g4-study` was
  registered there through the orket agent API (kind generic, roots = remote STUDIES_ROOT only).
  Remote orket allows only 4 running jobs (`max_running_jobs`, admin setting).
- Remote library copy: `<remote study>/shared/packets-r001-lib` (library.csv sha256 4fed2666...).
- Smoke at 0.02 Gy passed on both machines (`.scratch/tests/2026-12-01__dose-rate-phsp500-10um-1Gy/`).

## Outputs and analysis

G(t) and absolute species numbers N(t) per rate (`analyze.py`), per-track G and pulse-by-pulse
evolution, production / consumption (`phsp_study_analysis.py`), figures (`phsp_study_plots.py`),
report `docs/dose-rate/dose-rate-phsp500-10um-1Gy.md`. Analysis after 09:00.

## Pre-authorised by approval

Scratch runs, the Study runs of the plan, the remote setup above, sync, analysis. No commit or push.
