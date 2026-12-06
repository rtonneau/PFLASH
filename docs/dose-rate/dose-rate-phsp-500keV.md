# Dose-rate sweep from a 500 keV phase space, 0.5 Gy, pristine Geant4 11.4.3

Study `2026-11-30__dose-rate-phsp-500keV` (data `${STUDIES_ROOT}/PFLASH/2026-11-30__dose-rate-phsp-500keV`,
plan r1, plan report in the Study folder). Draft: numbers checked, interpretation short.

## Setup

- **Tracks.** `phsp-record`: 500 keV e⁻ broad beam, 1.2×10⁶ primaries, every inward crossing of a
  4 µm cube at 1 mm depth (12,215 histories, `runs/phsp/r001`). `phsp-replay --physics option2`
  with the new `/phsp/packets/output` turned each history into a precursor packet at 1 ps:
  11,425 packets, 790 histories with no precursor in the box (`runs/packets/r002`; `r001` is a
  stray run whose library went outside the Study, not used).
- **Chemistry.** `examples/dose-rate-study` `history` (doseCutoff), stock kernel
  (`sourceActivation false`), 4 µm reflecting box, IRT_syn, PureWater, pH 7, no O₂. Tracks arrive
  as a Poisson process at the dose rate until 0.5 Gy (about 220 tracks, 0.5016 Gy mean).
- **Pairing.** Realization *r* of every rate uses the same block of tracks (consecutive disjoint
  blocks of `library.csv`), the same source and chemistry seeds, so arrival times differ only by the
  1/rate factor. Checked: same firstPacket/lastPacket per realization at every rate; per-track G at
  1 ps is identical across rates (e⁻aq 4.15 ± 0.02, ·OH 5.15 ± 0.02).
- **Runs.** 1, 100, 10³, 10⁶ Gy/s: 16 realizations; 10⁴, 10⁵ Gy/s: 24. All 112 runs succeeded,
  every ledger `allPassed`. Wall time 1,000 to 2,400 s per run.
- **Outputs used.** `species.csv` (common grid, ends at beam-off), `species_age.csv` (50 points per
  decade after each arrival), `reactions.csv`, `activations.csv`, `snapshots.h5` (10 frames per decade).

Caveat on energy: the option2 deposit per history is 4 % below stage 1 (863 ± 13 vs 902 ± 14 eV,
paired z = −3.0; option2 turns DNAFast and Auger on). Doses and G use the option2 deposit, which is
the one that produced the molecules.

## End of deposition (beam-off)

`species.csv` stops at the last arrival, so "beam-off" is a different time per rate (0.51 s at
1 Gy/s, 0.51 µs at 10⁶ Gy/s): the low rates have had time to react, the high rates show the young
tracks. G (/100 eV), mean over realizations, SE ≤ 0.03 for all entries
(`analysis/pulse/output/paired_beamoff.csv`):

| Gy/s | e⁻aq | ·OH | H· | H₂ | H₂O₂ | H₃O⁺ | OH⁻ |
|---|---|---|---|---|---|---|---|
| 1 | 0.04 | 0.11 | 0.06 | 1.05 | 0.84 | 0.04 | 0.00 |
| 100 | 0.17 | 0.77 | 0.48 | 1.07 | 0.74 | 0.09 | 0.03 |
| 10³ | 0.79 | 1.55 | 0.79 | 0.85 | 0.58 | 0.44 | 0.27 |
| 10⁴ | 1.93 | 2.28 | 0.79 | 0.59 | 0.54 | 2.07 | 0.49 |
| 10⁵ | 2.40 | 2.56 | 0.70 | 0.53 | 0.53 | 2.93 | 0.52 |
| 10⁶ | 2.68 | 2.74 | 0.70 | 0.48 | 0.54 | 3.19 | 0.47 |

Paired differences to 1 Gy/s (same tracks, same seeds) are in `paired_dg.png`; H₂O₂ is
−0.30 ± 0.01 at ≥ 10⁴ Gy/s, H₂ −0.57 ± 0.01 at 10⁶ Gy/s.

![paired difference to 1 Gy/s](dose-rate-phsp-500keV/paired_dg.png)

G(t) on the common grid (G_cum, G_final, mean ± SE per rate): `analysis/gvalues/output/`.

## Production over the irradiation

From `reactions.csv` (`production.csv`, G units): molecules produced and consumed by reactions
between the first track and beam-off, plus the 1 ps yield of every track. The balance
1 ps yield + produced − consumed = N(beam-off) closes within 0.08 /100 eV for e⁻aq and H₃O⁺ and
0.05 for ·OH (reactions logged at the 1 ps point are counted in both the yield and the log).

| Gy/s | e⁻aq consumed | ·OH consumed | H₂O₂ produced | H₂ produced | inter-track reactions per run |
|---|---|---|---|---|---|
| 1 | 4.33 | 5.42 | 1.24 | 0.84 | 6,284 |
| 100 | 4.06 | 4.71 | 1.05 | 0.84 | 4,641 |
| 10³ | 3.42 | 3.86 | 0.82 | 0.61 | 3,242 |
| 10⁴ | 2.29 | 3.06 | 0.70 | 0.36 | 964 |
| 10⁵ | 1.82 | 2.76 | 0.66 | 0.29 | 130 |
| 10⁶ | 1.54 | 2.54 | 0.64 | 0.24 | 16 |

At low rate most consumption is by the bulk acid-base buffer and late homogeneous chemistry
long after each track; at 10⁶ Gy/s beam-off comes 0.5 µs after the first track, so little has
reacted. Inter-track reactions fall with rate because so does the time window.

## Per-track (pulse) G

Per-track G_k(a) = 100 (N_k(a) − N just before track k) / E_k, from `species_age.csv`; the rate
curve is the ratio over all tracks still alone at age a (`pulse_g.csv`; plotted where ≥ 50 % of the
tracks reach that age). All rates share the isolated-track curve up to the mean arrival gap
(2.3 ms at 1 Gy/s to 2.3 ns at 10⁶ Gy/s), then depart from it: inter-track reactions and the
decay of earlier tracks' species both enter the box count. At 1 Gy/s the isolated-track values at
1 µs are e⁻aq 2.48, ·OH 2.54, H₂O₂ 0.53, H₂ 0.51.

![per-track G versus age](dose-rate-phsp-500keV/pulse_g.png)

Pulse by pulse (`pulse_by_pulse.csv`): per-track G at 1 ns is flat with track index up to 10⁵
Gy/s (e⁻aq ≈ 3.7) and falls from 3.5 to about 3.0 over the first 50 tracks at 10⁶ Gy/s, as the
box fills. At 100 ns, 10⁴ Gy/s drifts from 2.5 to 2.1 over the irradiation. The tail beyond
track ~220 holds only the longer realizations and is noisy.

![pulse by pulse](dose-rate-phsp-500keV/pulse_by_pulse.png)

## Movies

`analysis/figures/output/movie_<run>.mp4`, realization 0 of each rate (3D molecules coloured by
species, 10 frames per decade, box outline 4 µm).

## Reproduce

```
g4-study analyze dose-rate-phsp-500keV gvalues  --from rate-* -- python studies/analyze.py --plan <configs/rate-r/plan.json> --runs-dir <runs/rate-r> ... --out {output}
g4-study analyze dose-rate-phsp-500keV pulse    --from rate-* -- python studies/phsp_study_analysis.py --runs-dir <runs/rate-r> ... --out {output}
g4-study analyze dose-rate-phsp-500keV figures  --from rate-* -- python studies/phsp_study_plots.py --pulse <pulse> --gvalues <gvalues> --out {output} --movie-run <snapshots.h5> ...
```
(scripts in `examples/dose-rate-study/studies/`; the exact command lines are in each analysis stamp).
