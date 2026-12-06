# Alkaline track chemistry (pH 11 to 13, O2 0 to 21 %): literature and PFLASH coverage

Research note, 2026-12-06. Scope: water radiolysis by low-LET radiation (10 MeV
electrons), 25 °C, pH 11 to 13, dissolved O2 0 to 21 % (0 to 0.27 mM with
kH = 1.3 mM per atm O2, the value used by `/chem/env/scavenger ... %`), times from the
end of the spur stage (~1 ns) to milliseconds.

Status markers used below:

- **[V]** read in the primary source during this research (page or table given).
- **[S]** read in a secondary source that quotes the primary one (named).
- **[R]** recalled, not verified in a source during this research. Check before use.

Sources actually opened:

- Buxton, Greenstock, Helman, Ross, *J. Phys. Chem. Ref. Data* 17, 513 (1988),
  doi:10.1063/1.555805 (EndNote record 43). Table 2 (p. 518) and Sec. 1.1.3 (p. 516).
  The PDF is an OCR scan; values garbled by OCR are flagged.
- Elliot and Bartels, *The Reaction Set, Rate Constants and g-Values for the Simulation of
  the Radiolysis of Light Water over the Range 20° to 350 °C Based on Information
  Available in 2008*, AECL report 153-127160-450-001 (2009) (EndNote record 175).
  Appendix A, Tables A-1 to A-4 (pp. A-2 to A-5). **These tables are at 20 °C**, the
  first tabulated temperature; the 25 °C values come from the report's fit functions,
  which were not evaluated here.
- Horne et al., *J. Phys. Chem. B* 120 (2016), doi:10.1021/acs.jpcb.6b06862,
  Supporting Information Tables S4 and S7 (EndNote record 194): 25 °C values quoted
  from Elliot and Bartels 2009.
- Ershov and Gordeev, *Radiat. Phys. Chem.* 77, 928 (2008), doi:10.1016/j.radphyschem.2007.12.005,
  table of O⁻ reactions (p. 933), recommended values taken from Buxton 1988.
- Domnanich and Severin, *ACS Omega* 7, 25860 (2022), doi:10.1021/acsomega.2c03540,
  reaction table p. 4 (the same numbers as Tonneau2025 Table 2, see section 2.4).
- Geant4 11.4.3 source, `$DEV_DIR/GEANT4/geant4-v11.4.3-source/source/processes/electromagnetic/dna/`
  (paths below are relative to that directory).
- PFLASH sources at commit `096e5c4`.

Not opened (no access or not found): Bielski et al., *J. Phys. Chem. Ref. Data* 14, 1041
(1985) (HO2/O2⁻); Ferradini and Jay-Gerin, *Res. Chem. Intermed.* 26, 549 (2000) (pH
minireview); Dainton and Watt, *Nature* 195, 1294 (1962); Hayon (1960s alkaline yields);
the Swiatla-Wojcik and Buxton alkaline spur modelling papers. Their numbers below are [R] or
[S] only.

---

## 1. Which chemistry dominates at pH 11 to 13

### 1.1 Acid-base equilibria that switch over in this pH range

| Equilibrium | pKa (25 °C) | Rate constants | Status |
|---|---|---|---|
| OH ⇌ O⁻ + H⁺, done through OH + OH⁻ ⇌ O⁻ + H2O | 11.9 (Buxton); 11.73 (Elliot 25 °C, via Horne S4); 11.84 at 20 °C (Elliot Table A-3) | Buxton: k(OH + OH⁻) = 1.2e10 (Sec. 1.1.3) or 1.3e10 (Table 2), k(O⁻ + H2O) = 1.8e6 M⁻¹s⁻¹, i.e. k₋ ≈ 1e8 s⁻¹ (Sec. 1.1.3). Elliot 25 °C: 1.27e10 / 1.40e6 M⁻¹s⁻¹ [S Horne S4]; 20 °C: 1.18e10 / 9.97e5 [V Table A-2] | [V] |
| H2O2 ⇌ HO2⁻ + H⁺, through H2O2 + OH⁻ ⇌ HO2⁻ + H2O | 11.73 (Elliot 25 °C) [S]; 11.84 at 20 °C [V Table A-3]; 11.65 is the classic value [R] | Elliot: same constants as OH/O⁻ (1.27e10 / 1.40e6) [S] | |
| H ⇌ e_aq + H⁺, through H + OH⁻ ⇌ e_aq + H2O | 9.6 (Buxton Table 1) [V]; 9.56 (Elliot 25 °C) [S]; 9.74 at 20 °C [V] | Buxton: k(H + OH⁻) = 2.2e7, k(e_aq + H2O) = 1.9e1 M⁻¹s⁻¹ [V Table 2]. Elliot 25 °C: 2.44e7 / 1.74e1 [S] | |
| HO2 ⇌ O2⁻ + H⁺ | 4.8 (4.81 Elliot 25 °C [S]; 4.83 at 20 °C [V]) | irrelevant above pH 7: only O2⁻ | |
| H2O ⇌ H⁺ + OH⁻ | pKw 14.0 (25 °C); Elliot molar pKw 14.17 at 20 °C [V] | k(H⁺ + OH⁻) = 1.18e11 (Elliot 25 °C [S]), 1.43e11 is the older value used in Geant4 | |
| O⁻ + O2 ⇌ O3⁻ | | k_f = 3.6e9 (Buxton) [V]; 3.75e9 / k_b = 2.62e3 s⁻¹ (Elliot 25 °C) [S]; 3.47e9 / 1.90e3 s⁻¹ at 20 °C [V Table A-4] | |

**Units trap (important for section 2).** Elliot writes O⁻ + H2O, HO2⁻ + H2O and
e_aq + H2O as bimolecular in M⁻¹s⁻¹, with [H2O] ≈ 55.3 M outside the constant. This is
proved by Table A-3: the listed pK_OH = 11.84 at 20 °C equals pK_H2O − log(k_f/k_b) =
15.92 − log(1.18e10 / 9.97e5) = 15.92 − 4.07 = 11.85, where pK_H2O = 15.92 is the
dissociation constant *including* water (pK_w + log 55.3). Read as a first-order rate in
s⁻¹ instead, the same pair gives pKa = 14.17 − 4.07 = 10.1, which is wrong by 1.7 pH units.
So the first-order rate is k_b × 55.3 ≈ 7.7e7 s⁻¹ (25 °C), matching Buxton's k₋ ≈ 1e8 s⁻¹.

### 1.2 Consequences at pH 11, 12, 13 (bulk [OH⁻] = 1e-3, 1e-2, 1e-1 M; [H⁺] = 1e-11, 1e-12, 1e-13 M)

Pseudo-first-order rates computed from the constants above (25 °C, activity coefficients
ignored, see 2.5):

| Process | pH 11 | pH 12 | pH 13 | Comment |
|---|---|---|---|---|
| OH → O⁻ (k = 1.3e10 × [OH⁻]) | 1.3e7 s⁻¹ (77 ns) | 1.3e8 s⁻¹ (7.7 ns) | 1.3e9 s⁻¹ (0.77 ns) | O⁻/OH at equilibrium: 0.13 at pH 11, 1.3 at pH 12, 13 at pH 13 (pKa 11.9). At pH 13 the oxidising radical is ~93 % O⁻ from the end of the spur stage on. |
| H → e_aq (k = 2.2e7 × [OH⁻]) | 2.2e4 s⁻¹ (45 µs) | 2.2e5 s⁻¹ (4.5 µs) | 2.2e6 s⁻¹ (0.45 µs) | At pH ≥ 12 H atoms that escape the spur turn into e_aq within µs; in competition with H + O2 (2.1e10 × 2.7e-4 M = 5.7e6 s⁻¹ at 21 % O2). |
| e_aq + H⁺ (k = 2.3e10 × [H⁺]) | 2.3e-1 s⁻¹ | 2.3e-2 s⁻¹ | 2.3e-3 s⁻¹ | Negligible. e_aq lifetime in deaerated alkaline water is set by e_aq + H2O (19 × 55.3 ≈ 1.0e3 s⁻¹, ~1 ms) and by second-order recombination (e_aq + e_aq, e_aq + O⁻, e_aq + O2⁻...). With 21 % O2: e_aq + O2 at 1.9e10 × 2.7e-4 = 5.2e6 s⁻¹ (~0.2 µs). |
| H2O2 → HO2⁻ | as OH | as OH | as OH | Molecular H2O2 yield shows up as HO2⁻ above pH 11.7. |
| Spur H3O⁺ + bulk OH⁻ (1.2e11 × [OH⁻]) | 1.2e8 s⁻¹ (8 ns) | 1.2e9 s⁻¹ (0.8 ns) | 1.2e10 s⁻¹ (0.08 ns) | The radiolytic H3O⁺ (g ≈ 4.8 at 1 ps, Buxton Fig. 2) is neutralised during spur expansion at pH 13. This removes e_aq + H3O⁺ → H in the spur, the main pH effect on early yields. |
| O3⁻ → O⁻ + O2 | 2.6e3 s⁻¹ | | | O3⁻ (from O⁻ + O2, 3.6e9 × 2.7e-4 = 1e6 s⁻¹ at 21 % O2) is a reservoir that releases O⁻ on the ~0.4 ms scale; its protonation (O3⁻ + H⁺ 9e10 [R in PFLASH code]) is irrelevant above pH 11. |
| O2⁻ disproportionation | | | | Very slow in alkaline solution: O2⁻ + O2⁻ has no reliable measurement (k < 0.3 M⁻¹s⁻¹, Bielski 1985 [R]); HO2 + O2⁻ (9.7e7, Bielski [R]; 9.47e7 at 20 °C, Elliot Table A-1 [V]) needs HO2, whose fraction is 10^(4.8−pH). O2⁻ lives into the ms-s range and is removed by radical reactions (O2⁻ + OH, O2⁻ + O⁻, e_aq + O2⁻). |

### 1.3 Reactions that dominate in alkaline track chemistry, with compilation values (M⁻¹s⁻¹, 25 °C unless noted)

Buxton = Table 2 p. 518 [V]; Elliot 20 °C = Tables A-1, A-4 [V]; Elliot 25 °C = via Horne SI S4/S7 [S].

| Reaction | Buxton 1988 | Elliot & Bartels 2009 | Note |
|---|---|---|---|
| e_aq + O⁻ → 2 OH⁻ | 2.2e10 | — | key in alkaline spurs (replaces e_aq + OH) |
| e_aq + OH → OH⁻ | 3.0e10 | 3.34e10 (20 °C) | |
| e_aq + e_aq → H2 + 2OH⁻ | 2k = 1.1e10 | 6.20e9 (20 °C, as k) | grows in importance at high pH because e_aq + H3O⁺ is gone |
| e_aq + H → H2 + OH⁻ | 2.5e10 | 2.49e10 (20 °C) | |
| e_aq + H2O2 → OH + OH⁻ | 1.1e10 | 1.22e10 (20 °C) | |
| e_aq + HO2⁻ → O⁻ + OH⁻ | 3.5e9 | — | Buxton lists the products as 2OH⁻ + OH (OCR), Ershov lists → OH⁻ + O⁻ |
| e_aq + O2 → O2⁻ | 1.9e10 | 2.11e10 (20 °C) | |
| e_aq + O2⁻ → (H2O2/HO2⁻) + OH⁻ | 1.3e10 | 1.19e10 (20 °C) | |
| e_aq + H2O → H + OH⁻ | 1.9e1 | 1.74e1 (25 °C) [S] | first order: × 55.3 |
| H + OH⁻ → e_aq | 2.2e7 | 2.44e7 (25 °C) [S]; 1.86e7 (20 °C) | |
| OH + OH⁻ → O⁻ | 1.3e10 | 1.27e10 [S] | |
| O⁻ + H2O → OH + OH⁻ | 1.8e6 | 1.40e6 [S] | first order: × 55.3 |
| OH + O⁻ → HO2⁻ | "< 2e10"? (OCR garbled; Ershov quotes Buxton as 2.0e10) | — | |
| O⁻ + O⁻ (+H2O) → HO2⁻ + OH⁻ | no reliable measurement listed (OCR unclear) | — | Ershov: 1.0e9 (range 0.9-8.4e9), [S] |
| O⁻ + H2 → H + OH⁻ | 8.0e7 | 1.17e8 (20 °C) | |
| O⁻ + H2O2 → O2⁻ + H2O | 5e8 | lumped with OH + HO2⁻: 7.49e9 (20 °C) | |
| O⁻ + HO2⁻ → O2⁻ + OH⁻ | 4e8 | 6.65e8 (20 °C); 7.86e8 (25 °C) [S] | |
| O⁻ + O2 → O3⁻ | 3.6e9 | 3.47e9 (20 °C); 3.75e9 (25 °C) [S] | |
| O3⁻ → O⁻ + O2 | — | 1.90e3 s⁻¹ (20 °C); 2.62e3 s⁻¹ (25 °C) [S] | Ershov: 3.3e3 s⁻¹ |
| O⁻ + O2⁻ (+H2O) → O2 + 2OH⁻ | 6.0e8 | 6.00e8 [S] | |
| O⁻ + O3⁻ → 2 O2⁻ | — | — | Ershov 7.0e8 [S] |
| OH + O3⁻ → O2 + HO2⁻ | — | — | Ershov 8.5e9 [S] |
| OH + HO2⁻ → HO2 + OH⁻ | 7.5e9 | see O⁻ + H2O2 | |
| OH + O2⁻ → O2 + OH⁻ | 8e9 | 1.02e10 (20 °C) | |
| HO2 + OH⁻ → O2⁻ + H2O | — | 1.27e10 / reverse 1.63e-1 M⁻¹s⁻¹ (× 55.3 gives pKa 4.85, consistent) [S] | |
| HO2 + O2⁻ | — | 9.47e7 (20 °C) | Bielski 9.7e7 [R] |

Bielski 1985 (HO2/O2⁻) was not accessible; its values are [R].

---

## 2. PFLASH coverage

### 2.1 How pH becomes bulk ions and reactions

- `src/geometry/DnaChemistryWorld.cc:87-91`: `pKw = 14.0`, [H2O] = 55.3 M,
  [H3Op(B)] = 10^-pH, [OHm(B)] = 10^-(14-pH). Concentrations, no activity coefficients,
  no ionic strength, 25 °C only. `/chem/env/pH` is a free double (line 26).
- Geant4 turns concentrations into counts with `floor(Avogadro × c × V)`
  (`utils/src/G4DNAScavengerMaterial.cc:197`). In the default 1 mm box (V = 1e-6 L) pH 13
  gives 6.0e4 H3Op(B) and 6.0e16 OHm(B): no rounding problem. Rounding matters only for
  small boxes: H3Op(B) at pH 13 floors to 0 for a box below ~25 µm side (fewer than 1 ion),
  which switches every reaction with H3Op(B) off. Not a problem for the tracked chemistry
  at pH 11-13 because those reactions are negligible there anyway.
- Bulk H3Op(B)/OHm(B) counts never change: `ReduceNumber...`/`AddNumber...` return early
  for H2O, H3O⁺, OH⁻ (`G4DNAScavengerMaterial.cc:99-130`, comment "suppose that pH is not
  changed during simu"). At pH 11-13 the radiolytic consumption of OH⁻ is negligible
  (0.1 µM per Gy order), so this is acceptable.
- Rate of a bulk reaction (`processes/src/G4DNAScavengerProcess.cc:147-160`):
  propensity = N × k / (V × N_A); for an "H2O" partner the rate constant is used directly
  as a first-order rate (line 157-159). PFLASH therefore enters water reactions as
  k_bimolecular × 55.3 M (e.g. `PureWaterReactions.cc:167, 177, 180`).
- Equilibrium gating (reaction types 6, 7, 8): `G4DNAScavengerMaterial.cc:64-69` creates
  three `G4ChemEquilibrium` objects with a 10 µs window. A bulk reaction of type N is
  allowed only when `IsEquilibrium(N)` is true (`G4DNAScavengerProcess.cc:191-195`), i.e.
  within 10 µs after a reaction of *another* type that involved one of that equilibrium's
  two species (`utils/src/G4ChemEquilibrium.cc`, `SetEquilibrium`; header
  `G4ChemEquilibrium.hh:78-80` closes the window). The status starts closed (`Reset`).
  The window is opened by tracked reactions only through `G4DNAMakeReaction`
  (`models/src/G4DNAMakeReaction.cc:91`), which the IRT models use
  (`G4DNAIndependentReactionTimeModel.cc:42`), and by bulk reactions
  (`G4DNAScavengerProcess.cc:279`). The SBS reaction path (`G4DNAMolecularReaction.cc`)
  has no such call. `G4ChemEquilibrium::Initialize` identifies each equilibrium from the
  *first* reaction-table entry of that type only.

PureWater uses the gates: type 6 on O2⁻ + H3Op(B) and HO2 + H2O; type 7 on HO2⁻ + H2O
and H2O2 + OHm(B); type 8 on O⁻ + H2O and OH + OHm(B) (`PureWaterReactions.cc:170-189`).
Tonneau2025 uses the same types on R64/R65, R68/R69, R72/R73 (`Tonneau2025Reactions.cc:140-142`).

**Effect at high pH (from reading the code, not tested by a run).** At pH 13 the key
conversion OH + OH⁻ → O⁻ (1.3e9 s⁻¹) is type 8, so it fires only while the type-8 window is
open. OH's other bulk reaction, OH + H2O (type 0, 0.06 s⁻¹), essentially never fires, so the
window depends on some tracked reaction involving OH or O⁻ (any IRT reaction of OH, e.g.
OH + OH, e_aq + OH, opens it for 10 µs). Under IRT_syn that is likely in a dense track
early on; for isolated OH far from others, or later than 10 µs after the last such
reaction, OH would not convert to O⁻. Under SBS, tracked reactions never open the window,
so OH + OH⁻ is reachable only after a bulk reaction of another type touches OH/O⁻ (e.g.
O⁻ + O2 → O3⁻, type 0, but O⁻ must exist first). The gating was designed for near-neutral
pH (Geant4 UHDR example); at pH 11-13 it is a real risk that OH/O⁻ partitioning is wrong.
**This needs a test**: run PureWater at pH 13, IRT_syn and SBS, and compare the O⁻/(OH+O⁻)
ratio at 10 ns-1 µs with the equilibrium value 0.93.

A second code observation, also unverified by a run: in `PostStepGetPhysicalInteractionLength`
the reaction is chosen first with probability a_i/a_0, then the time is drawn with
interaction length 1/a_i of the *chosen* channel (`G4DNAScavengerProcess.cc:182, 222`),
not 1/a_0. When one channel dominates (OH at pH 13: OH⁻ 1.3e9 vs H2O 0.06 s⁻¹) the error
is negligible; with two comparable channels the mean waiting time is too long by up to
the number of channels. Also, if the chosen channel is gated, the step returns DBL_MAX and
no other channel can fire in that step (line 192-195). Relevant for O⁻ with 21 % O2? O⁻
channels at pH 13: H2O 7.7e7 to 1e8 s⁻¹ (type 8), O2 1e6 s⁻¹ (type 0): one dominates, fine.
For e_aq at pH 13 with 21 % O2: O2 5e6 s⁻¹ vs H2O 868 s⁻¹: fine.

### 2.2 Equilibria as forward/backward pairs

| Pair | PureWater | Tonneau2025 | BoscoloChem | Farokhi2023 |
|---|---|---|---|---|
| OH + OH⁻ ⇌ O⁻ + H2O | yes: OHm(B) 1.27e10 (type 8) / H2O 1.8e6 × 55.3 = 9.95e7 s⁻¹ (type 8). pKa = 14 − log(1.27e10/9.95e7) = **11.89** | R72 1.33e10 / R73 1.27e6 **s⁻¹** → pKa **9.98** | no O⁻ at all | no O⁻ tracked |
| OH ⇌ O⁻ + H3O⁺ | yes: 0.0602 s⁻¹ / 9.56e10 → pKa **12.2** (inconsistent with the pair above: 11.89) | R60 9.43e-2 s⁻¹ / R61 5.02e10 → pKa 11.73 | no | no |
| H2O2 + OH⁻ ⇌ HO2⁻ + H2O | 1.27e10 (type 7) / 1.36e6 × 55.3 = 7.5e7 s⁻¹ → pKa 11.77 | R68 1.33e10 / R69 1.27e6 s⁻¹ → pKa 9.98 | only H3O⁺ + HO2⁻ → H2O2 one way (2.0e10) | no |
| H2O2 ⇌ HO2⁻ + H3O⁺ | 7.86e-2 s⁻¹ / 4.78e10 → 11.78 | R62/R63 → 11.73 | no | no |
| H + OH⁻ ⇌ e_aq + H2O | bulk 2.49e7 (tracked pair 2.51e7) / 15.7 × 55.3 = 868 s⁻¹ → pKa 9.54 | R67 2.2e7 / R66 19.0 s⁻¹ → pKa 8.0 (should be × 55.3 → 9.7) | H + OH⁻ 2e7 one way; no e_aq + H2O | no |
| H ⇌ e_aq + H3O⁺ | 6.32 s⁻¹ / 2.11e10 → 9.52 | R71 5.83 / R70 2.09e10 → 9.55 | e_aq + H3O⁺ one way | e_aq + H3O⁺ one way |
| HO2 + OH⁻ ⇌ O2⁻ + H2O | 1.27e10 / 0.15 × 55.3 → 4.82 | R56 1.33e10 / R57 0.155 s⁻¹ → 3.07 (×55.3 → 4.8) | one way H3O⁺ + O2⁻ | no |
| O⁻ + O2 ⇌ O3⁻ | forward (tracked, bulk O2) + O3⁻ → O⁻ + O2 2.66e3 s⁻¹ | R47 3.75e9 / R53 2.62e3 s⁻¹ | no O⁻/O3⁻ | forward only (bulk), O3⁻ has no further reaction |
| H3O⁺ + OH⁻ | 1.43e11 tracked, 1.13e11 bulk | R59 1.18e11 | 1.0e11 | 1.13e11 |

The Tonneau2025 header already records the R57/R66/R69/R73 units question as open
(`header/chemistry/catalog/Tonneau2025Reactions.hh:72-76`). Elliot's Table A-3 settles it
(section 1.1): those four values are M⁻¹s⁻¹ and must be multiplied by [H2O]. Domnanich and
Severin 2022, whose reaction table carries the same numbers, says in its footnote a that
it dropped the water concentration from rate expressions that Pastina et al. had written
with it ("only the numerical expressions of the rate constants are given"), which is the
likely origin of the missing factor. As implemented, Tonneau2025 puts the OH/O⁻ and
H2O2/HO2⁻ switch at pH ≈ 10 instead of 11.7-11.9 and the H/e_aq switch at pH 8 instead of
9.6. At pH 11-13 this overestimates O⁻ and HO2⁻ fractions by about a factor 55 relative to
the acid form below the pKa (it does not matter much at pH 13, where both are mostly basic
anyway, but it matters at pH 11-12).

### 2.3 Reactions important at pH 11-13, per Chemistry

PureWater (`PureWaterReactions.cc:88-146`) has the most complete alkaline set. Values that
differ notably from Buxton/Elliot:

- OH + O⁻ → HO2⁻: **1.0e9** (line 131, copied from the Geant4 UHDR example
  `examples/extended/medical/dna/UHDR/src/ChemOxygenWaterBuilder.cc:310`). Buxton gives
  ~2e10 (Ershov quotes 2.0e10, Tonneau2025 R13 2.5e10). A factor 20 too low; at pH 12-13,
  where OH and O⁻ coexist in the track, this is a main OH/O⁻ recombination channel to HO2⁻.
- O⁻ + O⁻ → H2O2 + 2OH⁻: 1.0e8 (line 139, UHDR line 374). Ershov's recommended value is
  1.0e9 [S]; Buxton's entry could not be read reliably. Product H2O2 vs HO2⁻ is equivalent
  after the H2O2/HO2⁻ equilibrium.
- H + O⁻: 2.0e10 vs Tonneau 1.0e10 (Buxton value not identified in Table 2).
- O⁻ + H2O2 → HO2 + OH⁻ 5.55e8: products HO2 + OH⁻ instead of O2⁻ + H2O; equivalent above
  pH 5 after HO2 → O2⁻. Rate consistent with Buxton 5e8.
- O2⁻ + O2⁻ 1.0e2 (line 116): far above the measured < 0.3 [R Bielski]; small absolute
  effect, but it is the only O2⁻ self-removal at high pH, so it inflates O2⁻ decay at ms.
- Bulk O⁻ + H3Op(B) 9.56e10 (line 179) vs tracked H3Op + Om 4.78e10 (line 126) and vs
  R61 5.02e10: the bulk value is twice the others; it sets the OH⁻-free pKa to 12.2.
- e_aq + H2O as 15.7 × 55.3 = 868 s⁻¹ vs Buxton 19 × 55.3 = 1.05e3 s⁻¹: fine.
- Missing at high pH: e_aq + O3⁻ (1.6e10 in Tonneau R10), H + O3⁻, HO2 + O3⁻, O2⁻ + O3⁻,
  O⁻ + O3⁻ is present (7e8), OH + O3⁻ present (8.5e9). e_aq + O3⁻ matters with O2 present
  at pH 12-13 (O3⁻ is the main O⁻ sink); it is absent.
- H + HO2⁻ and O2⁻ + HO2⁻/H2O2 (slow) missing; minor.

Tonneau2025 (`Tonneau2025Table.cc`): has all O⁻, O3⁻, HO2⁻ reactions of section 1.3 and
O3/HO3, with sensible values (from Domnanich/Pastina, mostly Elliot 25 °C), and full
forward/backward pairs. Its defect is the units of R57, R66, R69, R73 (section 2.2).
R61, R63, R65 (H3O⁺ + O⁻/HO2⁻/O2⁻) are irrelevant at high pH. R16 (OH + O3⁻ + H2O →
2O2⁻ + H3O⁺) produces H3O⁺ that at pH 13 is neutralised at once; harmless.

BoscoloChem (`BoscoloChemReactions.cc`): no O⁻, no O3⁻, no OH ⇌ O⁻ and no H2O2 ⇌ HO2⁻
equilibria, no bulk OH⁻/H3O⁺ reactions; `/chem/env/pH` has no effect. H + OH⁻ → e_aq is
only tracked (2e7), against track OH⁻ only. Unusable above pH ~10.

Farokhi2023 (`Farokhi2023Reactions.cc`): 9 base reactions, no O⁻ chemistry (O⁻ + O2 is a
bulk reaction only, and O⁻ is produced only by water dissociation), no acid-base. Unusable
above pH ~10.

### 2.4 Pre-chemical stage

Dissociation channels and initial yields are shared by all Chemistries (CLAUDE.md) and do
not depend on pH. That matches the usual assumption (pH acts after ~1 ps, through spur
reactions). Not checked further here.

### 2.5 Limits and untested parts above pH 7

1. **Ionic strength.** At pH 13 (0.1 M NaOH) I ≈ 0.1 M. Activity coefficients of
   monovalent ions are ≈ 0.78 (Davies equation [R]), so [OH⁻] = 10^(pH−14)/γ is ~25 %
   higher than PFLASH's 10^(pH−14) if pH means activity. Ion-ion rate constants
   (e_aq + O2⁻, e_aq + HO2⁻, e_aq + O⁻, O⁻ + HO2⁻, O⁻ + O2⁻, H3O⁺ + OH⁻) change with I
   (Brønsted-Bjerrum); Buxton Sec. 4.2.2 discusses ionic strength effects for e_aq
   [V title only]. Nothing in PFLASH or Geant4 models this, and the Na⁺ counter-ions are
   not present. Diffusion-controlled ion-pair rates in the IRT also use Onsager
   screening-free Debye factors [R]. Treat pH 13 results as ±25 % on ion concentrations.
2. **pKw fixed at 14.0** (`DnaChemistryWorld.cc:87`), 25 °C only.
3. **Equilibrium gating** (section 2.1): untested above pH 7, high risk for OH/O⁻.
4. **Inconsistent pKa between two routes** in PureWater (11.89 vs 12.2 for OH/O⁻).
5. **Tonneau2025 units** of R57/R66/R69/R73 (section 2.2).
6. **Partial (type 1) treatment** of ionic pairs: `partial()` reactions get
   `SetReactionType(1)`; for k_obs ≥ k_diff the activation rate is ≤ 0 and PFLASH only
   warns (`DnaChemistryList.cc:591-616`). Which alkaline pairs trigger it was not checked
   (needs a run's log). Bulk reactions ignore types 0/1 (rate used directly).
7. **Bulk-count rounding**: fine for the default box, but H3Op(B) floors to 0 at pH 13 for
   boxes below ~25 µm (section 2.1).
8. No test in `test/` covers pH ≠ 7 (not exhaustively searched; no `pH` assertions were
   found in the files read).

---

## 3. Validation data for alkaline water (low LET)

What was verified:

- Neutral reference at 1e-7 s (Buxton Fig. 2, p. 517) [V]: g(e_aq) 2.6, g(H) 0.6,
  g(OH) 2.7, g(H2) 0.45, g(H2O2) 0.7, g(H3O⁺) 2.6 (molecules/100 eV). Buxton Table 1
  gives primary yields at pH 7 (e_aq 2.6-2.7 range [OCR]).
- Elliot and Bartels 2009, Table 3-1: g-values at near-neutral pH, room temperature, low LET
  (title verified on the contents page; numbers not read).

Recalled or secondary only (verify before use):

- A 1967 AEC report (NASA NTRS 19690000167, scanned, unreadable here) is quoted by a web
  search summary as giving, at pH 13, g(e_aq) ≈ 3.04, g(H) ≈ 0.53, g(OH) ≈ 2.81, vs
  g(e_aq) 2.65 at pH 7, and a total radical yield constant above pH 12 [S, low confidence].
- Dainton and Watt, *Nature* 195, 1294 (1962): radical yields vs pH in γ-radiolysis;
  the classic finding is a rise of g(e_aq) and g(OH)+g(O⁻) above pH ~12 by ~0.3-0.5
  [R].
- Hayon (Trans. Faraday Soc., 1960s): alkaline molecular and radical yields; g(H2) about
  0.45 constant to pH 13, g(H2O2) decreasing slightly at high pH [R].
- Ferradini and Jay-Gerin 2000 (*Res. Chem. Intermed.* 26, 549): review concluding the
  alkaline yields are still contradictory and uncertain [S, abstract only].
- Swiatla-Wojcik and Buxton (diffusion-kinetic modelling, alkaline water): g(OH)+g(O⁻) and
  g(H2O2)+g(HO2⁻) independent of base concentration below 0.01 m, diverging above [S,
  search snippet].
- El Omar et al., *RSC Adv.* (2015/16), pulse radiolysis at pH 13.2: H2O2/HO2⁻ yield
  9.6e-8 mol/J (≈ 0.93 /100 eV) for **high-LET** radiation [S]; not low LET.
- Cobut et al. 2005 Monte Carlo: g(H2) insensitive to pH 1-13 [S, tentative].
- Plante 2011 (*Radiat. Environ. Biophys.* 50, 405, doi:10.1007/s00411-011-0368-7) covers
  pH 0.4-7 only; Bian et al. 2023 (*Phys. Med. Biol.* 68, doi:10.1088/1361-6560/acd90d)
  Geant4-DNA pH 5-9 only (from PubMed abstracts). No Geant4-DNA validation above pH 9 was
  found.

**Not determined:** a reliable, tabulated set of measured g-values at 100 ns-1 µs for
pH 11-14 with low-LET radiation. The primary papers (Dainton and Watt 1962, Hayon,
Fielden and Hart, Ferradini and Jay-Gerin 2000 and its references) must be obtained.

---

## 4. Summary for the new code

- Closest Chemistry: **PureWater** (forward/backward bulk pairs with correct ~11.8-11.9
  pKa for OH and H2O2, full O⁻/O3⁻/HO2⁻ set). Fix before use at pH 11-13: OH + O⁻ (1e9 →
  2e10), O⁻ + O⁻ (1e8 → ~1e9, check source), the bulk O⁻ + H3Op(B) value (pKa 12.2 vs
  11.9), add e_aq + O3⁻ and the other O3⁻ reactions, lower O2⁻ + O2⁻.
- Tonneau2025 has the best reaction list but needs ×55.3 on R57, R66, R69, R73.
- BoscoloChem and Farokhi2023 lack the alkaline chemistry entirely.
- Geant4 side: the type 6/7/8 10 µs equilibrium gating and the scavenger-process
  channel-time sampling were written for neutral pH; test them at pH 13 before trusting
  O⁻/OH partitioning. No ionic-strength or activity model exists.
- Open unknowns: experimental alkaline g-values at 100 ns-1 µs; 25 °C values from the
  Elliot fit functions (only 20 °C tables and Horne's 25 °C excerpt were read); Bielski
  1985 values (not opened); the Buxton entries for OH + O⁻ and O⁻ + O⁻ (OCR garbled).
