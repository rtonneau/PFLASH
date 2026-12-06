# Dose-rate sweep from a 500 keV phase space, box at 10 µm, 1 Gy, pristine Geant4 11.4.3

Study `2026-12-01__dose-rate-phsp500-10um-1Gy` (data
`${STUDIES_ROOT}/PFLASH/2026-12-01__dose-rate-phsp500-10um-1Gy`, plan r1,
`.claude/plans/2026-12-01-dose-rate-phsp500-10um-1Gy.md`). Draft: numbers checked, interpretation
short. Same pipeline as `dose-rate-phsp-500keV.md`, with the box near the surface, 1 Gy and seven
rates.

## Setup

- **Tracks.** `phsp-record`: 500 keV e⁻ from z = −0.5 mm into a 1 mm water cube, 3×10⁶ primaries,
  every inward crossing of a 4 µm box whose front face is 10 µm deep (box centre 12 µm, 1 µm DNA
  shell): 22,675 histories, 706 eV per history (`runs/phsp/r001`). `phsp-replay --physics option2`
  turned them into 22,227 precursor packets at 1 ps (448 histories left nothing in the box,
  `runs/packets/r001`). Stage-2 vs stage-1 deposit: paired z = −0.37, so option2 agrees with
  stage 1 here (in the 1 mm study it was 4 % low).
- **Chemistry.** `examples/dose-rate-study` `history` (doseCutoff), stock kernel, 4 µm reflecting
  box, IRT_syn, PureWater, pH 7, no O₂. Tracks arrive as a Poisson process at the dose rate until
  1 Gy: 560 tracks per realization on average (441 to 604), 1.003 Gy mean, about 714 eV per track.
- **Pairing.** Realization *r* of every rate uses the same block of the library and the same seeds.
  Checked: same firstPacket/lastPacket per realization at all 7 rates, and per-track G at 1 ps is
  the same at every rate (e⁻aq 4.12 to 4.16, ·OH 5.10 to 5.15, SE 0.004).
- **Runs.** 1, 10, 100, 10³, 10⁴, 10⁵, 10⁶ Gy/s, 20 realizations each: 140 runs, all succeeded,
  every ledger `allPassed`. 43 ran on sphy-21-19, 97 on sphy-21-23 (its own pristine 11.4.3 DLLs, the
  same `history.exe`). Nine 10⁶ Gy/s runs (r1e6_005 to 013) failed in the first pass and were re-run
  on sphy-21-23. Wall time 2,200 to 9,600 s per run.

## End of deposition (beam-off)

`species.csv` stops at the last arrival, so beam-off is a different chemistry age per rate (1.0 s at
1 Gy/s, 1.0 µs at 10⁶ Gy/s). G (/100 eV), mean of 20 realizations, SE ≤ 0.02
(`analysis/pulse/output/paired_beamoff.csv`):

| Gy/s | e⁻aq | ·OH | H· | H₂ | H₂O₂ | H₃O⁺ | OH⁻ |
|---|---|---|---|---|---|---|---|
| 1 | 0.02 | 0.06 | 0.02 | 0.90 | 0.68 | 0.02 | 0.00 |
| 10 | 0.03 | 0.16 | 0.09 | 1.05 | 0.78 | 0.02 | 0.00 |
| 100 | 0.08 | 0.42 | 0.21 | 1.07 | 0.73 | 0.05 | 0.02 |
| 10³ | 0.35 | 0.99 | 0.44 | 1.00 | 0.61 | 0.22 | 0.15 |
| 10⁴ | 1.40 | 1.95 | 0.77 | 0.71 | 0.55 | 1.35 | 0.47 |
| 10⁵ | 2.31 | 2.51 | 0.72 | 0.53 | 0.53 | 2.78 | 0.52 |
| 10⁶ | 2.62 | 2.70 | 0.69 | 0.48 | 0.53 | 3.15 | 0.48 |

Paired differences to 1 Gy/s (same tracks, same seeds), SE ≤ 0.02: H₂O₂ +0.11 at 10 Gy/s, then
−0.15 at ≥ 10⁵ Gy/s; H₂ +0.15 to +0.17 at 10 to 100 Gy/s, −0.42 at 10⁶ Gy/s. H₂O₂ and H₂ are not
monotonic in rate: at 1 Gy/s the 1 s after the last tracks lets the late homogeneous chemistry
consume part of both (H₂O₂ consumed 0.58 at 1 Gy/s vs 0.49 at 10 Gy/s; H₂ 0.040 vs 0.017).

![paired difference to 1 Gy/s](dose-rate-phsp500-10um-1Gy/paired_dg.png)

G(t) on the common grid (G_cum, G_final, mean ± SE per rate): `analysis/gvalues/output/`.

## Production over the irradiation

From `reactions.csv` (`production.csv`, G units): molecules produced and consumed by reactions
between the first track and beam-off, plus the 1 ps yield of every track. The balance
1 ps yield + produced − consumed = N(beam-off) closes within 0.09 /100 eV for every species and rate.

| Gy/s | e⁻aq consumed | ·OH consumed | H₂O₂ produced | H₂ produced | inter-track reactions per run |
|---|---|---|---|---|---|
| 1 | 4.33 | 5.60 | 1.26 | 0.70 | 15,805 |
| 10 | 4.24 | 5.44 | 1.27 | 0.84 | 13,652 |
| 100 | 4.15 | 5.17 | 1.18 | 0.84 | 12,128 |
| 10³ | 3.86 | 4.52 | 0.95 | 0.77 | 10,923 |
| 10⁴ | 2.81 | 3.42 | 0.75 | 0.48 | 5,810 |
| 10⁵ | 1.90 | 2.80 | 0.67 | 0.30 | 993 |
| 10⁶ | 1.59 | 2.58 | 0.64 | 0.25 | 116 |

## Per-track (pulse) G

Per-track G_k(a) = 100 (N_k(a) − N just before track k) / E_k, from `species_age.csv`
(`pulse_g.csv`; plotted where ≥ 50 % of the tracks reach that age). All rates share the
isolated-track curve up to the mean arrival gap (1.8 ms at 1 Gy/s to 1.8 ns at 10⁶ Gy/s), then
depart from it. Isolated-track values (1 Gy/s): at 1 ns e⁻aq 3.72, ·OH 3.84, H₂O₂ 0.37, H₂ 0.33;
at 1 µs e⁻aq 2.50, ·OH 2.57, H₂O₂ 0.52, H₂ 0.50. At 10⁶ Gy/s the 1 ns values are already
e⁻aq 2.98, ·OH 2.97, H₂O₂ 0.52, H₂ 0.43.

![per-track G versus age](dose-rate-phsp500-10um-1Gy/pulse_g.png)

Pulse by pulse (`pulse_by_pulse.csv`): per-track e⁻aq G at 1 ns is flat with track index at
≤ 10⁴ Gy/s (≈ 3.7), slightly lower at 10⁵ Gy/s (≈ 3.6), and falls from 3.7 to about 2.9 over the
first ~50 tracks at 10⁶ Gy/s as the box fills. At 100 ns, 10⁴ Gy/s drifts from 2.8 to about 1.0
over the irradiation. The tail beyond track ~440 holds only the longer realizations and is noisy.

![pulse by pulse](dose-rate-phsp500-10um-1Gy/pulse_by_pulse.png)

## Analysis fix (2026-12-04)

At 10⁵ and 10⁶ Gy/s two tracks sometimes arrive less than 1 ps apart (8 of the 20 runs at
10⁶ Gy/s, one pair each). The first track of such a pair has no `species_age.csv` rows.
`phsp_study_analysis.py` then took zero as the count before the second track and credited it with
the whole box (up to 10⁴ e⁻aq), which pushed the 10⁶ Gy/s 1 ps yield to 4.75 ± 0.19 and broke the
production balance (residual 0.5 to 0.7). The script now takes the base from the latest earlier
arrival that has rows, and gives that entry the energy of both tracks. Beam-off G, paired ΔG and
`gvalues` did not use this path and are unchanged.

## Movies

`analysis/figures/output/movie_<run>.mp4`, realization 0 of each rate (3D molecules coloured by
species, 10 frames per decade, box outline 4 µm).

## Reproduce

```
g4-study analyze <study> gvalues  --from rate-* -- python studies/analyze.py --plan <configs/rate-r/plan.json> --runs-dir <runs/rate-r> ... --out {output}
g4-study analyze <study> pulse    --from rate-* -- python studies/phsp_study_analysis.py --runs-dir <runs/rate-r> ... --out {output} --jobs 8
g4-study analyze <study> figures  --from gvalues --from pulse -- python studies/phsp_study_plots.py --pulse <pulse> --gvalues <gvalues> --out {output} --movie-run <snapshots.h5> ...
```
(scripts in `examples/dose-rate-study/studies/`; the exact command lines are in each analysis stamp).
