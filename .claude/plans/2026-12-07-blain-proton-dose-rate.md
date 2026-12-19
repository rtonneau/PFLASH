# Plan: proton dose-rate study for comparison with Blain et al. 2022

Status: draft, waiting for approval. Run plan JSON: `.scratch/plan-blain-proton.json`.

## Question

How do the G-values of the main radiolysis species (e⁻aq, ·OH, H·, H₂, H₂O₂, H₃O⁺, OH⁻, plus O₂⁻/HO₂ with O₂)
change over time and with dose rate (1 to 10⁶ Gy/s, 1 Gy), when low-LET protons (1.14 keV/µm, as in
Blain 2022) irradiate a 4 µm reflecting pure-water box under a continuous beam? Two media: no O₂ and
21 % O₂. Neither has a pH buffer.

Target to reproduce: Blain 2022 Table 2. G(H₂O₂) falls by 23 % at 40 Gy/s and by 38 ± 4 % on a plateau
above 7.5 kGy/s. Their samples were air-equilibrated and H₂O₂ was measured ~15 min after irradiation.

## Pipeline

This reuses the pipeline of study 2026-12-01 (phase space → packets → dose-rate history), with protons
instead of 500 keV electrons.

1. **Phase space** (`examples/phase-space-source`, `phsp-record`)
   - Protons along +z into a 1 mm water phantom.
   - One 4 µm scoring box (1 µm shell) per 50 µm lattice cell. Box centre at 500 µm depth, so that
     delta rays up to the maximum energy (~120 keV, range ~0.2 mm) are in equilibrium.
   - The beam covers one lattice cell uniformly (broad-beam equivalence, ADR 0014).
   - 3×10⁵ primaries. About 0.6 % of protons cross the box, giving ~1900 proton crossings, plus the
     histories in which only delta rays enter the box.
2. **Packets** (`phsp-replay --physics option2`): molecules at 1 ps per history.
   - Check the mean box deposit per proton crossing: it should be ≈ 4.6 keV (1.14 keV/µm × 4 µm).
3. **History** (`examples/dose-rate-study`, `history`, mode `doseCutoff`)
   - 4 µm reflecting box, IRT_syn, PureWater network.
   - Poisson arrivals until 1 Gy, then a 1 s post-beam window (`postBeamNs = 1e9`).
   - 1 Gy takes about 85 proton tracks (against ~560 for 500 keV e⁻).
   - **One track history per realization, shared by every case.** Realization r has its own
     `firstPacket` (a fixed block of the one packet library), `sourceSeed` and `chemistrySeed`. All
     14 runs of realization r (7 rates × 2 media) use these same three values.
     - Same packets in the same order: doseCutoff stops at the same packet at every rate, because the
       stop depends only on the cumulative deposit.
     - Same arrival pattern: the arrival times are the same exponential draws, scaled by 1/Ḋ.
     - Only the time scale and the medium change between the 14 runs.
     - Every difference between rates or media is therefore a paired difference.
     - Checks, as done in study 2026-12-01: the same first and last packet in all 14 runs of a
       realization, and the same per-track G at 1 ps at every rate.
   - The 8 realizations use 8 consecutive, non-overlapping blocks of the library (~100 packets each).

## Choices (shortest runs that still answer the question)

- **Energy.** The LET matters, not the nominal 68 MeV. 68 MeV gives ~0.98 keV/µm (PSTAR); Blain's
  1.17 keV/µm is at the sample, after the foil and windows. Use ~56 MeV, tuned in the smoke run so that
  the Geant4-DNA box deposit gives 1.14 ± 0.03 keV/µm.
- **Rates.** 1, 10, 100, 10³, 10⁴, 10⁵, 10⁶ Gy/s.
  - 1 Gy/s stands for the conventional rate. Mean gap between tracks: ~12 ms at 1 Gy/s, ~60 ms at
    0.2 Gy/s; in both cases every track is isolated.
  - 0.1 or 0.2 Gy/s would add 5–10 s of chemistry per run for no change in track overlap. Optional,
    if the budget allows: 0.2 Gy/s, 8 runs per medium.
- **Dose.** 1 Gy, as in study 2026-12-01, so the results compare directly with study A. Blain used
  5–80 Gy, which is out of reach.
- **Post-beam window: 1 s.** It gives G at the same time after beam-off for every rate (beam-off is 1 s
  after the start at 1 Gy/s, 1 µs at 10⁶ Gy/s), which answers the read-out-time objection of the 08/12
  deck. H₂O₂ at beam-off + 1 s is the value compared with Blain.
- **Repetitions.** 8 realizations per case (20 in study 2026-12-01). Each realization has ~2800 H₂O₂
  molecules at 1 Gy. Expected SE of G(H₂O₂) about 0.02 per rate, smaller on paired differences.
  - Why not more: the overnight budget below.
- **No pH.** The bulk H₃O⁺(B)/OH⁻(B) concentrations are set to 0. Water hydrolysis reactions (H₂O
  partner) stay.
- **O₂ 21 %.** Bulk O₂ = 0.21 × 1.3 mM = 0.27 mM, through the existing bulk reactions e⁻aq/H/O⁻ + O₂
  (already in the copied `BuildPureWaterBulkReactions`). Bulk O₂ is not depleted: 1 Gy consumes
  ~0.3 µM, negligible.

## Budget: ~12 h overnight on SPHY-21-19 (20 threads) and SPHY-21-23 (12 threads)

- Study 2026-12-01 ran 24 processes at once. Its 1 Gy runs took a median of 1.3 h (0.6–2.7 h).
- Here: 2 media × 7 rates × 8 = 112 runs at ~1.5–2.5 h each (1 s post-beam added; proton tracks
  untested). That is ~170–230 process-hours, so 7–10 h on 24 slots, plus a tail of up to ~2.7 h.
- If the smoke run gives more than 2 h per run, drop to 6 realizations, not to fewer rates.

## Code changes (examples/dose-rate-study, before any Study run)

1. `HistoryConfig`: new key `pH = none | <value>` (default 7, the current behaviour). With `none`, the
   H3Op(B) and OHm(B) concentrations are 0.
2. `HistoryConfig`: new key `o2Percent = <value>` (default 0; kH = 0.0013 M as in PFLASH). It sets the
   bulk O2 concentration in `PureWaterChemistryWorld`.
3. Write both in `ledger.json` and in the `medium` string; add unit tests of the config parser.
4. Check that `phsp-record`/`phsp-replay` handle a proton primary (GPS particle, option2 proton models).

## Steps

1. Code changes 1–3, ctest green, rebuild against pristine 11.4.3.
2. Scratch smoke run (`.scratch/tests/`), about 30 min:
   - 10⁴ protons through record → replay; check the LET and the hit fraction, and tune the energy.
   - Time two short histories (10 tracks at 1 Gy/s and at 10⁶ Gy/s, 1 s post-beam), one per medium.
   - Adjust the estimates and repetitions in the run plan.
3. `g4-study new blain-proton-dose-rate`; run plan dry-run and approval; save.
4. Study runs `phsp` and `packets` (~25 min); then submit the 112 history runs to orket overnight.
5. Next day: sync (ask first), then analyze: `gvalues` (G(t) per rate and medium) and
   `paired` (ΔG versus 1 Gy/s, and ΔG(O₂) per rate).
   - Figure: H₂O₂ at beam-off + 1 s versus rate, relative to 1 Gy/s, over Blain's Table 2.
6. Report `docs/dose-rate/dose-rate-proton-blain.md`; close the Study.

## Smoke results (2026-12-07, `.scratch/tests/blain-smoke/`)

Phase space:
- 56 MeV protons, 3×10⁵ primaries, box at 500 µm depth, 148 s on 16 threads.
- Protons reach the box at 55.4 MeV.
- 2385 histories: 1945 with a proton crossing, 440 with delta rays only.

Packets (option2):
- 2369 packets with molecules, 4 s.
- Stage-2 deposit 3.69 keV per history. Total deposit / proton crossings / 4 µm = **1.13 keV/µm**:
  56 MeV is kept.
- About 108 histories per realization reach 1 Gy, so 8 realizations use ~870 of the 2369 packets.
  3×10⁵ primaries are enough.

Stage-1 deposit is 2.0× the stage-2 deposit (7.54 vs 3.69 keV, z = −26). For electrons the two
agreed (z = −0.37 in study 2026-12-01).
- Likely cause: stage 1 double-counts the proton's energy loss inside its DNA region, which is only
  the 6 µm shell around each box. Not investigated.
- The phase space is still valid: the particles entering the box come from the option4 phantom
  upstream.
- The packets, the dose and the chemistry use stage 2 only. The report must state this.

Code: `pH = none | <value>` and `o2Percent` added to `history` (HistoryConfig, PureWaterMedium,
ledger `medium` and `mediumSettings`). ctest 16/16 on build-stock.

## Limits to state in the report

- 1 Gy in a 4 µm box, against 5–80 Gy in 1.4 mL.
- Continuous Poisson beam, against Blain's single ms pulse at UHDR.
- Chemistry to 1 s after beam-off, against their measurement at ~15 min.
- No pH buffer: the medium is unbuffered pure water, as in their ultrapure samples.

## As executed (2026-12-07 ~19:30)

- Timing runs found a defect: without the pH buffer, IRT_syn stops neutralising H₃O⁺/OH⁻ after
  ~42 ms. 525 + 530 ions remain at 14 µM for the rest of the 1 s window. IRT_syn searches partners
  only within ~0.5 µm (`G4IRTUtils::GetRCutOff`, tCutOff 1 µs).
- The 1 s post-beam window was also too slow (51–80 min for 0.18 Gy).
- User decision: **pH 7 buffer, post-beam 1 ms**. Run plan r2. The `pH = none` support stays in the
  code, unused.
- Study runs `phsp/r001` (2494 histories) and `packets/r001` (2482 packets, 3.69 keV per history,
  stage 2) are done.
- Configs: `<study>/configs/<case>/`, generated from `studies/study_blain_<case>.json` with
  `make_configs.py --paired-blocks --absolute-library`.
  - Blocks start at 0, 114, 218, 329, 441, 544, 636, 760.
  - Seeds 71200 + r and 7120000 + r.
  - Identical in all 14 cases (checked).
- Local SPHY-21-19: realizations 0–4 (70 runs), orket, 16 at once.
- Remote sphy-21-23: realizations 5–7 (42 runs), orket, 11 at once.
  - Worktree `PFLASH-study` at 096e5c4 plus the local diff, from a bundle.
  - Same `history.exe` (sha256 2d5251ae...).
  - Dotfiles fast-forwarded from a bundle to d37e402.
  - Library copy in `<study>/shared/packets-r001/lib` (library.csv hash matches).
- Next morning: `g4-study sync` on both machines (ask first), then copy the remote run folders back.
