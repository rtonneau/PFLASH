# Published data on dose-rate effects on e_aq, OH and H2O2 yields in water

Purpose: list the measurements and simulations a dose-rate-aware Geant4-DNA code
(10 MeV electrons, 0.1 to 1e4 Gy/s mean, continuous and pulsed, O2 0-21 %,
pH 7 and 11-13) could be validated against.

Method: PubMed search and metadata (abstracts), plus web search for records
outside PubMed (OSTI, arXiv). Values below are taken from the abstracts unless
marked otherwise; full texts were **not** read, so pulse structure details
missing from an abstract are marked "n/a in abstract". Items marked
**[unverified]** were recalled or only seen as a search snippet; check them
before citing.

Stage column: **track** = yield up to about 1 us (spur/track stage);
**end** = end-of-chemistry/escape or stable product measured minutes later.

## (a) Classic pulse radiolysis: dose per pulse

| Entry | Beam / time structure | Quantity, method | Effect | Stage |
|---|---|---|---|---|
| Anderson & Hart 1961, "Radiation chemistry of water with pulsed high intensity electron beams", OSTI 4818829 (https://www.osti.gov/biblio/4818829) | pulsed electrons, high intensity (dose/pulse n/a in record) | H2O2 in O2-saturated neutral water | G(H2O2) **higher** than for gamma rays, explained by radical-radical competition; Hahn 2025 (below) cites a ~60 % increase. **[record only]** | end |
| Short, Olson, Trumbore, Fanning 1978, e_aq decay vs pulse dose, spur-model fit (OSTI 4782517 snippet) | ns/sub-ns electron pulses, ~80 Gy (8000 rad) vs < 2 Gy/pulse | e_aq absorbance 100 ps-1 us | model fits at 80 Gy/pulse; deviations at low pulse dose after 0.1 us. **[snippet only]** | track |
| Pimblott/LaVerne-type computer study "Effects of pulse dose on hydrated electron decay kinetics in the pulse radiolysis of water" (CAS catalogue record) | simulated pulses | e_aq decay | dose-per-pulse acceleration of e_aq decay. **[title only; authors/DOI not verified]** | track |
| Sehested, Fielden & Hart, Hochanadel-type high-dose-rate molecular yields (H2, H2O2 up at high dose/pulse) | — | — | **[recalled, not located]** | end |

Gap: no classic dose-per-pulse data at pH 11-13 located in this pass.

## (b) FLASH-era H2O2 and O2 depletion measurements

| Citation | Beam, energy | Time structure | Dose | O2 / pH | Method | Effect | Stage |
|---|---|---|---|---|---|---|---|
| Montay-Gruel et al. 2019, PNAS 116:10943, doi:10.1073/pnas.1901777116 | electrons (eRT6, Lausanne) | FLASH > 100 Gy/s vs CONV 0.07-0.1 Gy/s | n/a in abstract | water, n/a | H2O2 assay | **lower** H2O2 at FLASH (magnitude not in abstract) | end |
| Kacem et al. 2022, Radiother Oncol 175:197, doi:10.1016/j.radonc.2022.07.011 | electrons and transmission protons, CONV photons | e- >= 1400 Gy/s; p 0.1 and 1260 Gy/s | n/a | water | H2O2 assay (+ zebrafish) | H2O2 depends on temporal structure and beam type; details in full text | end |
| Sunnerberg et al. 2023, PMB 68:165014(16), doi:10.1088/1361-6560/ace877 | UHDR electron linac | mean 0.14-1500 Gy/s (pulse rate and SSD); instantaneous 1e2-1e6 Gy/s | n/a | **4 % albumin**, not pure water | H2O2 and pO2 (phosphorescence) | H2O2 per Gy ~3.3x lower at 1500 vs 0.14 Gy/s; dO2 also falls; mean dose rate the main predictor; 7.51 mol H2O2 per mol O2 consumed | end |
| Zhang et al. 2024, Med Phys 51:7439, doi:10.1002/mp.17335 | 9 MeV e- (600 vs 0.62 Gy/s); 430 MeV/u C; 200 kV X (10 vs 0.1 Gy/s) | 1- vs 3-spill UHDR | several levels | 1 % O2, 1 % O2+5 % CO2, 21 % O2; N2O, NaNO3 | Amplex UltraRed | UHDR **lower** G(H2O2); e_aq scavengers (N2O, NO3-) remove the dose-rate effect -> attributed to e_aq + OH; electrons: 3-spill lower than 1-spill | end |
| Blain et al. 2022, Radiat Res 198:318, doi:10.1667/RADE-22-00021.1 | 68 MeV protons (plateau) | 0.2 Gy/s vs 40 Gy/s-60 kGy/s | n/a | pure water | Ghormley triiodide | drop from 0.2 Gy/s to 1.5 kGy/s, plateau at **-38 +/- 4 %** to 60 kGy/s | end |
| Kusumoto et al. 2024, Radiat Res 201:287, doi:10.1667/RADE-23-00244.1 | 230 MeV protons | 0.1-50 Gy/s | n/a | ultrapure water; MeOH+NaNO3 | Ghormley; Saltzman (e_aq); C3CA | H2O2 decreases with dose rate in pure water (increases with MeOH+NO3-); e_aq **-21 +/- 4 %**; 7OH-C3CA **-39 +/- 2 %** (0.1 -> 50 Gy/s) | end (e_aq probe: scavenged yield) |
| Weishaar et al. 2026, PMB 71(1), doi:10.1088/1361-6560/ae2cde | protons and C ions, varied pulse structures | wide range | n/a | pure water | H2O2 | **non-monotonic**: G(H2O2) rises up to 20-30 Gy/s then falls; instantaneous dose rate and pulse structure matter | end |
| Rothwell et al. 2026, Radiat Res 205:129, doi:10.1667/RADE-25-00190.1 | protons (and gamma) | ~120 Gy/s vs 1-5 Gy/s | n/a | deaerated and O2-saturated; MeOH, DMSO | H2O2 | G(H2O2) ~0.7 (deaerated), ~1.0 (O2-sat); **no significant** UHDR vs CDR difference; TOPAS-nBio agrees | end |
| Kwon et al. 2026, Med Phys 53:e70531, doi:10.1002/mp.70531 | 67.5 MeV protons (ARRONAX) | 0.2 Gy/s to ~6 kGy/s, single pulse | n/a | aerated / deaerated | Ghormley + Geant4-DNA 11.4-beta pulse module | aerated CDR G=2.13 exp / 2.18 sim; deaerated sim 1.56 (0.26 Gy/s) -> 1.22 (42 Gy/s), within ~1 % of exp; decrease is O2-dependent; CO2 matters | end |
| Mamiya et al. 2026, Radiat Res, doi:10.1667/RADE-25-00210.1 | C ions 373 and 90 MeV/u | 0.2-0.3 vs 75-100 Gy/s | n/a | water | OH, e_aq, H2O2 probes | yields lower at UHDR except H2O2 at 90 MeV/u (flat) | end |
| Thomas et al. 2024 (H2O2 vs dose rate) | — | — | — | — | — | **[not located]** in PubMed or web search | — |

O2 depletion (radiochemical oxygen depletion, ROD):

| Citation | Beam | Dose rate | Medium | Result |
|---|---|---|---|---|
| Cao et al. 2021, IJROBP 111:240, doi:10.1016/j.ijrobp.2021.03.056 | 10 MeV electrons | 300 vs 0.1 Gy/s | 5 % BSA, 23 C; mice | g(-O2) 0.34-0.37 uM/Gy CONV vs 0.28-0.30 uM/Gy UHDR |
| Jansen et al. 2022, Radiother Oncol, doi:10.1016/j.radonc.2022.08.024 | electrons, varied pulse/bunch patterns | various mean and bunch dose rates | **pure water** | O2 consumption depends on pulse pattern; correlates with biology |
| El Khatib et al. 2022, IJROBP 113:624, doi:10.1016/j.ijrobp.2022.03.016 | protons | FLASH vs CONV | BSA solution | g ~13 % higher CONV than FLASH at 75 uM O2; g falls below 25 uM |
| Van Slyke et al. 2022, Radiat Res 198:181, doi:10.1667/RADE-21-00232.1 | protons | ~100 vs ~0.5 Gy/s | HEPES/glycerol/glucose/GSH | 0.55 vs 0.37 mmHg/Gy (~25 % lower FLASH) |
| El Khatib et al. 2024, IJROBP 118:781, doi:10.1016/j.ijrobp.2023.09.019 | protons | 100 Gy/s vs CONV | intracellular | 0.58 uM/Gy, FLASH = CONV |
| Grilj et al. 2024, Radiother Oncol 201:110539, doi:10.1016/j.radonc.2024.110539 | 6 MeV electrons | 2-1300 Gy/s | mouse tissue (in vivo) | in vivo only; not a water benchmark |

## (c) Probe-based OH and e_aq versus dose rate

- Kusumoto et al. 2020, RSC Adv 10:38709, doi:10.1039/d0ra07999e: 27.5 MeV
  protons, 0.05-160 Gy/s, C3CA 0.2-20 mM (scavenging time 7-714 ns),
  aerated. G(7OH-C3CA) decreases with dose rate at every scavenging time.
  Note: 7OH-C3CA formation needs O2, so it mixes OH and O2 effects. Track-stage
  (scavenged) yield.
- Kusumoto et al. 2024 (above): C3CA -39 %, e_aq (Saltzman) -21 %, 230 MeV p.
- Mamiya et al. 2026 (above): C ions.
- No electron-beam C3CA, terephthalate or e_aq-vs-dose-rate data set was located
  in this pass. **Gap.**

## (d) Simulations of the dose-rate effect

| Citation | Code | Conditions | Prediction |
|---|---|---|---|
| Ramos-Mendez et al. 2020, Radiat Res 194:351, doi:10.1667/RADE-20-00084.1 | TOPAS-nBio inter-track | protons, single square pulses 1 ns/1 us/10 us | inter-track effects significant below LET 2 keV/um (so for electrons) |
| Alanazi et al. 2021, Radiat Res 195:149, doi:10.1667/RADE-20-00168.1 | IONLYS-IRT | 300 MeV p, N tracks per instantaneous pulse, calibrated on super-Fricke up to ~1e10 Gy/s | lower radical, higher molecular yields; onset time tau_c ~ 1/dose rate; large O2 consumption only > 1e9 Gy/s |
| Lai et al. 2021, PMB 66:025004, doi:10.1088/1361-6560/abc93b | gMicroMC | 4.5 MeV e-, 21 % O2 | O2 consumption ~0.22 uM/Gy, slight drop at highest instantaneous rate; no full depletion at 30 Gy |
| Boscolo et al. 2021, Radiother Oncol 162:68, doi:10.1016/j.radonc.2021.06.031 | TRAX-CHEM | 1 MeV e-, O2 | O2 removal matches experiment; depletion too small to explain FLASH |
| Labarbe et al. 2020, Radiother Oncol 153:303, doi:10.1016/j.radonc.2020.06.001 | homogeneous ODE (9 eqs) | continuous 1e-3-1e7 Gy/s, cell-like | radical-radical recombination, ROO lifetime |
| Hu et al. 2022, Biomed Phys Eng Express, doi:10.1088/2057-1976/ac52d9 | NASIC CPU-GPU IRT | complex beam time structures | method paper |
| Chappuis et al. 2023, Phys Med 108:102549, doi:10.1016/j.ejmp.2023.102549 | Geant4-DNA SBS vs IRT | 60Co H2O2 escape; 1 MeV e- O2 depletion | SBS vs IRT differ 7 % (H2O2), 10 % (O2) |
| Chappuis et al. 2024, Sci Rep 14:26707, doi:10.1038/s41598-024-76769-0 | Geant4-DNA + eRT6 linac model | 0.17, 1, 5, 10 Gy/pulse, 1.8 us pulse | earlier OH fall, less and shorter-lived O2- with dose/pulse; pulse shape no long-term effect |
| "Modeling water radiolysis with Geant4-DNA: impact of the temporal structure of the irradiation pulse under oxygen conditions", arXiv:2409.11993 (authors per Geant4 slides: T. A. Le et al. **[byline not verified]**) | Geant4-DNA (UHDR example lineage) | pulse structure, O2 | see paper |
| Okada et al. 2025, Med Phys 52:e70071, doi:10.1002/mp.70071 | MPEXS2.1-DNA (GPU SBS) | 55 MeV p, 0.02-500 Gy/s, 10 Gy, 0 / 25 % O2, 1 ms-1000 s | G(OH) relative 1.0 -> 0.12 at 500 Gy/s (10 ms); G(e_aq) flat 2.5 deoxygenated; O2 0.27 uM/Gy; **G(H2O2) +20 %** vs measured -20 to -40 % |
| Chaoui et al. 2026, PMB 71(12), doi:10.1088/1361-6560/ae7956 | TOPAS-nBio to 1 us + GillesPy2/ODE to 1e3 s | pulses 10 ns FWHM up to 1e8 Gy/s instantaneous; mean 0.28-1e5 Gy/s; 1-21 % O2; pH 0.4-7 | instantaneous 1e8 Gy/s: H2O2 -12 %; mean 500 Gy/s: H2O2 **+30 %** (0.17 vs 0.12 uM/Gy) |
| Tonneau et al. 2025, PMB 70:235021, doi:10.1088/1361-6560/ae1fcc | homogeneous ODE with dynamic pH, empirical G_F(D_R) | CDR vs UHDR, O2 levels | reproduces lower H2O2 at UHDR under physioxia via an empirical dose-rate G factor |
| Seco et al. 2026, Med Phys, doi:10.1002/mp.70383 | kinetic ROD model | literature ROD data | ROD dependence on dose rate and initial O2 |
| Hahn 2025, arXiv:2510.26928 | review/analysis | — | argues experiment-simulation disagreement on H2O2 may be overstated; cites Anderson & Hart (higher G(H2O2) at UHDR) |

## (e) Electron-beam water treatment / PFAS

- SUNY Stony Brook DOE report, OSTI 1837061 (https://www.osti.gov/biblio/1837061):
  e-beam PFAS removal favoured by pH 13 and low DO (2 mg/L); > 90 % PFOA/PFOS
  removal at 250/500 kGy. **No dose-rate values in the snippets seen.**
- 3M / Fermilab high-power accelerator reports (OSTI 2349585, 1970494) state that
  dose rate was a studied variable; values not read. **[snippet only]**
- No paper giving e_aq, OH or H2O2 yields (or dose per order) against dose rate
  at pH 11-13 was located. **Gap.**

## Known disagreement

Most measurements in pure water (Montay-Gruel 2019, Blain 2022, Zhang 2024,
Kusumoto 2024, Kwon 2026 for UHDR protons/electrons) give lower G(H2O2) at
UHDR. Most track-structure and kinetic simulations without empirical tuning
(Okada 2025: +20 %; Chaoui 2026: +30 % at 500 Gy/s mean; Alanazi 2021: higher
molecular yields) predict higher or unchanged H2O2. Exceptions: Kwon 2026
(Geant4-DNA pulse module, reproduces the decrease, O2-dependent), Rothwell 2026
(no significant effect in experiment and TOPAS-nBio), Weishaar 2026 (non-monotonic
experiment), and the classic Anderson & Hart increase. Proposed explanations:
e_aq + OH competition (Zhang 2024), third-order or missing reactions (Okada 2025),
impurities/CO2 (Kwon 2026), and mean vs instantaneous dose-rate definition
(Weishaar 2026, Sunnerberg 2023).

## Open items

- Full texts needed for pulse parameters (dose/pulse, pulse width, frequency)
  of Montay-Gruel 2019, Kacem 2022, Jansen 2022, Zhang 2024.
- Thomas et al. 2024 and the classic Sehested/Fielden-Hart dose-per-pulse
  molecular-yield papers were not located.
