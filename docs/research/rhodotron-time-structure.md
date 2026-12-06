# IBA Rhodotron 10 MeV electron beam: time structure

Research note, 2026-12-06. Question: what is the arrival-time structure of
electrons from an IBA Rhodotron (TT50/TT100/TT200/TT300/TT1000, any pulsed or
FLASH variant) at the sample, from the RF micro-bunch to the macro-pulse and
the scan, with currents, power, dose per pulse and dose rates?

Every number is tagged **[P]** (published, with its source) or **[I]**
(inferred here; arithmetic shown). Short searches only: this note is a first
pass, and the gaps listed at the end are real.

## Sources

- **[S1]** Y. Jongen, M. Abs, T. Delvigne, A. Herer, J.M. Capdevila, F. Genin,
  A. Nguyen, "Rhodotron accelerators for industrial electron-beam processing:
  a progress report", EPAC'96, paper THP076G.
  https://proceedings.jacow.org/e96/PAPERS/THPG/THP076G.PDF (read in full).
- **[S2]** J. Pottier, "A new type of RF electron accelerator: the Rhodotron",
  NIM B 40/41 (1989) 943. Cited by S1; not read.
- **[S3]** Jongen et al., EPAC'94 p. 527,
  https://proceedings.jacow.org/e94/PDF/EPAC1994_0527.PDF. Scanned PDF, text
  not extractable by the tools used; not read.
- **[S4]** "Using the Multirhodotron as an Advanced Rhodotron",
  arXiv:1911.06887. Seen only through a search snippet (bunch compression
  pi/2 to about pi/8, simulation); not read in full.
- **[S5]** US patent 10,743,401 "Vario-energy electron accelerator" (IBA).
  Search snippet only: TT1000, 2 m cavity, 3 to 7 MeV, 1.2 MeV/pass, up to
  630 kW. Not read in full.
- **[S6]** Fermilab/OSTI PFAS e-beam report, https://www.osti.gov/biblio/2349585.
  Search snippet only: Rhodotron 43 % wall-plug efficiency at 400 kW; a
  300 kW 10 MeV Rhodotron in a cost comparison; dose rate studied as a
  variable. Not read in full.

## 1. RF and micro-bunch

| Quantity | Value | Tag |
|---|---|---|
| Cavity mode | coaxial lambda/2, 107.5 MHz or 215 MHz | [P] S1 |
| TT200, TT300 RF | 107.5 MHz | [P] S1 |
| TT100 RF | 215 MHz | [P] S1 |
| RF period, 107.5 MHz | 1/107.5e6 = **9.30 ns** | [I] |
| RF period, 215 MHz | **4.65 ns** | [I] |
| Gun | gridded, "pulsed at the RF frequency", pulse width **60 deg of the RF period**, 35-40 kV injection | [P] S1 |
| Injected bunch length, 107.5 MHz | 60/360 x 9.30 ns = **1.55 ns** | [I] |
| Injected bunch length, 215 MHz | 60/360 x 4.65 = **0.78 ns** | [I] |
| Bunch length at exit | not found. If the pi/2 to pi/8 compression of S4 applied: 22.5/360 x 9.30 = 0.58 ns (107.5 MHz). Speculative | [I] |
| Bunch spacing at exit | one bunch per RF period (gun pulsed at f_RF): 9.30 ns (TT200/300), 4.65 ns (TT100) | [I] from S1 |
| Energy gain per pass | 1 MeV (TT200/300, 10 passes), 0.833 MeV (TT100, 12 passes) | [P] S1 |

Charge per micro-bunch, Q = I_mean / f_RF [I]:

- TT300 at the gun limit 18.5 mA [P S1]: 18.5e-3 / 107.5e6 = 172 pC =
  1.07e9 electrons.
- TT200 at 10 mA (100 kW / 10 MeV): 93 pC = 5.8e8 electrons.
- 1 uA (low-current research setting, assumed): 9.3 fC = 5.8e4 electrons.

Peak current inside a bunch [I]: 172 pC / 1.55 ns = 111 mA (TT300, injected
length); about 300 mA if the bunch is 0.58 ns.

## 2. CW versus macro-pulsed

- Standard industrial Rhodotrons are **CW**: "Rhodotron beams are C.W.
  (Continuous Wave), not pulsed as linacs" [P S1]; a 10 h CW test is
  reported for TT200 at 70 kW (search snippet of S1/S3 context).
- Mean current is set by the grid; S1 reports 0.2 % drift over hours and
  about 25 uA control accuracy [P].
- **Macro-pulsed operation**: a search snippet (LINAC'96 / PAC'05 Rhodotron
  papers, not read) says RF pulsing was developed for a photonuclear
  isotope-production Rhodotron to cut average wall power. No macro-pulse
  width, repetition rate or duty cycle was found for any model.
- No IBA document or paper found describing a FLASH-oriented or
  pulsed-for-dose-rate Rhodotron variant.

## 3. Power, current, models

| Model | Energy | Max beam power | Mean current at 10 MeV | Tag |
|---|---|---|---|---|
| TT100 | 3-10 MeV | 40 kW (35 kW guaranteed) | 4 mA (3.5) | [P] S1; current [I] = P/E |
| TT200 | 3-10 MeV | 100 kW (80 guaranteed; 110 achieved) | 10 mA | [P] S1; [I] |
| TT300 | 3-10 MeV | 200 kW (150 guaranteed; 185 shown, gun limit 18.5 mA) | 20 mA | [P] S1; [I] |
| TT1000 | 3-7 MeV | up to 630 kW | 90 mA at 7 MeV | [P] S5 snippet; [I] |
| TT50 | not found | | | |

## 4. Scanning horn

- Standard beam delivery: 90 deg bend, **scanning magnet at 100 Hz**, 1 m
  scan width [P S1]. S1: no limit on scan frequency because the beam is CW.
- Waveform (triangular vs sinusoidal), spot size at the product and conveyor
  speed: not found.
- Fixed-point time structure [I], assuming a triangular 100 Hz sweep over
  L = 1 m and a spot FWHM d = 3 cm (assumption): sweep speed v = 2 L f =
  200 m/s; dwell per pass d/v = 150 us; passes alternate direction, so the
  gaps between passes vary from near 0 to 10 ms (mean 5 ms) with position.
  Scan duty at a point d/L = 3 %.

## 5. Dose rates

No published dose-per-pulse or instantaneous dose rate for a Rhodotron was
found. Estimates [I], 10 MeV electrons at the water surface, collision
stopping power S/rho about 1.97 MeV cm^2/g (NIST ESTAR value for 10 MeV,
from memory, check), so D_rate [Gy/s] = phi [e/cm^2/s] x 1.97 x 1.602e-10:

- TT300 at 18.5 mA (1.155e17 e/s), unscanned spot of 10 cm^2 (assumed):
  phi = 1.16e16 -> **3.6e6 Gy/s** while on the spot; inside a bunch
  x 9.30/1.55 = **2.2e7 Gy/s**; dose per bunch 3.6e6 x 9.30e-9 = 34 mGy.
- Same beam scanned over 1 m x 3 cm = 300 cm^2: time-averaged 1.2e5 Gy/s
  under the horn; per-pass dose at a point about 3.6e6 x 150e-6 = 540 Gy
  (spot-area assumption dominates).
- 1 uA on 10 cm^2: 0.2 Gy/s mean; 1.8 nGy per bunch.

So the 0.1 to 1e4 Gy/s mean range maps onto roughly 0.5 uA to 50 uA on a
10 cm^2 unscanned field [I], i.e. far below industrial operating currents.
Depth-dose build-up and scatter are ignored here.

## 6. FLASH / high-dose-rate / water and PFAS

- FLASH: no Rhodotron study found in the searches run (web; PubMed and the
  EndNote library were not queried in this pass).
- Water/PFAS: S6 (Fermilab) cites the Rhodotron as the most energy-efficient
  commercial option (43 % at 400 kW) and treats dose rate as a variable; its
  numbers were not read.

## Open unknowns

1. Micro-bunch length at the 10 MeV exit (measured or simulated), and whether
   it differs between models.
2. Any macro-pulsed Rhodotron mode: pulse width, repetition rate, duty cycle,
   peak current (only a mention of RF pulsing for isotope production).
3. TT50 specifications; TT1000 current/time structure.
4. Scan waveform, spot size and horn geometry for current IBA horns.
5. Measured dose per pass and instantaneous dose rate in water or product.
6. Unread sources to pursue: S2, S3 (OCR needed), S4, S5, S6, LINAC'96
   THP69, PAC'05 RPAP025, PubMed and EndNote searches.
