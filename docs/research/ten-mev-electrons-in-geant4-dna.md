# 10 MeV electrons in Geant4-DNA: model limits and the phase-space route

_Research note, 2026-12-06. Question: what Geant4-DNA does with a 10 MeV
electron beam (IBA Rhodotron) in water, and what `examples/phase-space-source`
would need to handle one._

Source read: Geant4 **11.4.3** (`$DEV_DIR/GEANT4/geant4-v11.4.3-source`).
Paths below are relative to its `source/` directory. `EM/` stands for
`physics_lists/constructors/electromagnetic/src/`, `DNA/` for
`processes/electromagnetic/dna/models/src/`, `UTILS/` for
`processes/electromagnetic/utils/src/`.

## 1. Electron models from 10 MeV down to thermalisation

### 1a. `G4EmDNAPhysics_option2` (and 4, 6, 8)

All four constructors set the same electron limit, `emaxDNA = 1 MeV`
(`EM/G4EmDNAPhysics_option2.cc:63`, `_option4.cc:63`, `_option6.cc:73`,
`_option8.cc:63`), then call
`G4EmDNABuilder::ConstructStandardEmPhysics(emaxDNA, ...)` and
`G4EmDNABuilder::ConstructDNAElectronPhysics(emaxDNA, opt, ...)`
(`_option2.cc:78-84`). The msc model passed is `dnaGS` for options 2 and 4
and `dnaUrban` for 6 and 8 (`_option2.cc:79-80`, `_option4.cc:79-80`,
`_option6.cc:89-90`, `_option8.cc:79-80`).

**Above 1 MeV: standard models only** (`EM/G4EmDNABuilder.cc:168-198`):

| Process | Model | Active range |
|---|---|---|
| msc | Goudsmit-Saunderson (opt 2, 4) / Urban (opt 6, 8) | activation low limit `lowEnergyMSC = 1 MeV` (`:110`, `:181`) |
| eIoni | Moller-Bhabha | activation low limit `emin_elec` = 1 MeV (`:186-188`) |
| eBrem | Seltzer-Berger (2BS angles) | 1 MeV to `MaxKinEnergy` (`:192-196`) |

No ePairProd, no single Coulomb scattering, no relativistic brems model for
e- in this builder. Gamma: Livermore photoelectric, Klein-Nishina plus
LowEP Compton below 20 MeV, 5D conversion, Livermore Rayleigh (`:148-167`).

**Below 1 MeV: DNA models** (`EM/G4EmDNABuilder.cc:310-437`, function
`ConstructDNAElectronPhysics`):

| Process | opt 2 | opt 4 | opt 6 | opt 8 |
|---|---|---|---|---|
| Solvation (thermalisation) | macro-defined model, up to 7.4 eV | up to 10 eV | up to 11 eV | up to 11 eV (`:319-333`) |
| Elastic | Champion, 7.4 eV-1 MeV | Uehara screened Rutherford, 10 eV-1 MeV | CPA100 to 250 keV, then Champion to 1 MeV | same as 6 (`6 <= opt`, `:337-358`) |
| Excitation | Born, up to 1 MeV | Emfietzoglou to 10 keV, Born 10 keV-1 MeV | CPA100 to 250 keV, Born to 1 MeV | Born to 1 MeV (`:361-390`) |
| Ionisation | Born (`G4DNABornIonisationModel1`) to 1 MeV | Emfietzoglou to 10 keV, Born to 1 MeV | CPA100 to 250 keV, Born to 1 MeV | Born to 1 MeV (`:393-420`) |
| Vib. excitation, attachment | Sanche, Melton | none | none | Sanche, Melton (`:422-434`, skipped for 4 and 6) |

The 1 MeV ceiling is also inside the models: `G4DNABornIonisationModel1`
sets `highEnergyLimit[e-] = 1 MeV` (`DNA/G4DNABornIonisationModel1.cc:128`)
and returns zero cross section outside `[lowLim, highLim]` (`:363`);
`G4DNAChampionElasticModel` sets 1 MeV and warns if asked for more
(`DNA/G4DNAChampionElasticModel.cc:47, 115-118`). Raising `emaxDNA` in a
custom constructor would therefore give an electron above 1 MeV **no**
DNA interactions at all, not Born interactions at 10 MeV.

### 1b. `G4EmDNAPhysicsActivator` in a region on top of a standard list

`EM/G4EmDNAPhysicsActivator.cc:118` hardcodes `emaxDNA = 1 MeV`. For each
region listed in `G4EmParameters::RegionsDNA()` it calls
`DeactivateElectronProcesses` and then the same
`ConstructDNAElectronPhysics(emaxDNA, opt, fast, st, reg)` as above
(`:141-170`; `DNA_Opt5` maps to 4, `DNA_Opt7` to 6, `:150-165`).
`DeactivateElectronProcesses` (`:185-235`) adds, for that region only:

- msc: Goudsmit-Saunderson, active from 1 MeV to 100 MeV (`:190-207`), even if
  the outer list uses another msc model;
- eIoni: Moller-Bhabha with `G4UniversalFluctuation`, active from 1 MeV
  (`:213-221`);
- eBrem: Seltzer-Berger, active from 1 MeV (`:223-234`).

Outside the region the standard list stays. With `G4EmStandardPhysics_option4`
(what PFLASH's stage 1 uses): GS msc below `MscEnergyLimit` and WentzelVI plus
single Coulomb scattering above (`EM/G4EmStandardPhysics_option4.cc:228-240`),
Penelope ionisation below 100 keV and Moller-Bhabha above (`:243-246`;
default model from `processes/electromagnetic/standard/src/G4eIonisation.cc:92`),
Seltzer-Berger below 1 GeV and the relativistic model above (`:249-256`),
e+e- pair production (`:258`), lowest electron energy 100 eV (`:118`).

### What happens to an electron above 1 MeV inside a DNA region

- The DNA discrete processes give zero cross section above 1 MeV (above).
- Only msc, Moller-Bhabha eIoni and SB eBrem act. eIoni is a continuous
  process plus discrete delta rays **above the region's production cut**. Its
  along-step loss is skipped when the model is inactive
  (`UTILS/G4VEnergyLossProcess.cc:768`) and otherwise deposited as local
  continuous energy loss.
- **Chemistry is not seeded by that loss.** The water molecules (ionised or
  excited H2O, the pre-chemical stage input) are created only inside the DNA
  models' `SampleSecondaries` (calls to `CreateWaterMolecule` /
  `CreateSolvatedElectron` in `DNA/G4DNABornIonisationModel1.cc:591`,
  `G4DNABornExcitationModel1.cc:207`, `G4DNACPA100IonisationModel.cc:402`,
  `G4DNAEmfietzoglouIonisationModel.cc:434`, `G4DNAMeltonAttachmentModel.cc:258`,
  and others). A search of `processes/electromagnetic/standard/src` and
  `utils/src` finds no call to `G4DNAChemistryManager` or
  `CreateWaterMolecule`. So the energy a >1 MeV electron loses continuously
  in the region is dose without radiolysis. Only its delta rays above the cut
  (and their descendants, once below 1 MeV) are on DNA models and make
  species.
- Consequence: the delta-ray production cut in the DNA region decides how
  much of a fast electron's deposit produces chemistry. With a 0.7 mm region
  cut (what `phase-space-source` uses, below) the e- threshold in water is a
  few hundred keV (exact value: read the cut-table printout, not determined
  here), so almost all of the primary's local loss becomes chemistry-free
  continuous deposit.

### DNA models for relativistic electrons

None for water in 11.4.3 that any constructor uses:

- `G4DNARelativisticIonisationModel` covers 10 eV-1 GeV
  (`DNA/G4DNARelativisticIonisationModel.cc:112-113`) but only
  single-element materials; it returns zero for molecules (`:136`, `:249`)
  and is set up for gold (`:219`).
- `G4DNAELSEPAElasticModel` covers water from 10 eV to 10 MeV
  (`DNA/G4DNAELSEPAElasticModel.cc:87-89`), elastic only (no ionisation, no
  species). A search of `EM/*.cc` finds neither model in any constructor.

## 2. How `examples/phase-space-source` gets around the limit today

Sources: `examples/phase-space-source/README.md`, `src/RecordPhysicsList.cc`,
`docs/adr/0014-phase-space-crossing-rule.md`,
`docs/adr/0015-per-history-seeding.md`.

- **It does not get around the 1 MeV limit; it stays below it.** It was
  built and validated for 500 keV e- (README "Purpose", default macro
  `macros/record.mac`), where the primary and every secondary are below
  1 MeV, so in the DNA region everything is on DNA models (README
  "Physics").
- **Stage 1 (`phsp-record`)**: `G4EmStandardPhysics_option4` everywhere,
  then `AddDNA("DnaRegion", "DNA_Opt2")` and `G4EmDNAPhysicsActivator`
  (`src/RecordPhysicsList.cc`), default cut 1 um (990 eV in water), region
  cuts 0.7 mm for gamma/e-/e+ (README "Production cuts").
- **Geometry / DNA shell / lattice**: 5 mm G4_WATER phantom, 4 um scoring
  boxes at 1 mm depth, each inside its own DNA shell (box + 2 x 1 um); the
  shells are the region `DnaRegion`; the shells sit on a lateral Scoring
  lattice of pitch 50 um (99 x 99 boxes), and the beam is uniform over one
  lattice cell, so fluence = N / P^2 (README "Geometry", ADR 0014). The 1 um
  shell is about 20 times the range of a 990 eV electron, the condensed-history
  delta-ray threshold outside (README "Defaults: shell and pitch").
- **What is recorded**: every Inward crossing of any particle into a box
  (pre-step point at `fGeomBoundary` in the box): PDG, track ID, kinetic
  energy, box-frame position, direction, time, weight; stage 1 kills
  nothing; one history per (primary, box) with the stage-1 in-box deposit
  (README "Recording", format v1, ADR 0014).
- **Stage 2 (`phsp-replay`)**: one history per event in a water box of the
  same side (region `DnaRegion`, same cuts) inside a 2 um water margin for
  diffusion; physics `stage1` (option4 + activator, default) or `option2`;
  every particle is killed when it leaves the box; reseeded per history from
  (base seed, file ID, history index) (ADR 0015); then IRT_syn chemistry,
  PureWater + pH + O2, default end time 1 us (README "phsp-replay").
  Acceptance: the stage-2 mean in-box deposit matches stage 1 (ENERGY
  check).

## 3. What would change for a 10 MeV beam

**Range and phantom.** CSDA range of 10 MeV electrons in water: about
4.98 g/cm2, i.e. about 5.0 cm (NIST ESTAR, liquid water; value quoted from
the ESTAR table, not re-fetched in this session; cross-check
https://physics.nist.gov/PhysRefData/Star/Text/ESTAR.html). For scale, the
README's 500 keV figure (1.8 mm) is the ESTAR value too. So the phantom
must be at least about 6 cm deep, plus backscatter margin, versus 5 mm now.
Lateral reach (msc spreading plus bremsstrahlung photons, whose mean free
path in water is tens of cm at MeV energies) is centimetres, not the 1 mm
measured at 500 keV, so the lattice-equivalence condition (phantom wider
than the lateral reach, ADR 0014) needs a phantom several cm to tens of cm
wide, and the lateral-reach measurement of README "Defaults" has to be
redone. `phsp-record` caps the lattice at 10^6 boxes; pitch and phantom
side must be chosen together.

**Sample depth.** Not determined by the code; a design choice. The depth
dose of a 10 MeV beam rises to a broad maximum at a few cm and falls to
the practical range near 5 cm; choose depth by the target experiment
(sample behind a window, at build-up, at a fixed depth). The 1 mm depth of
the current default is in the build-up region at 10 MeV.

**Bremsstrahlung.** The radiative yield of 10 MeV electrons in water is a
few percent (ESTAR radiation yield, about 4 %, not re-fetched). Most photons
escape a cm-sized phantom; those that interact make Compton electrons that
can cross the box. The crossing rule already records photons and their
secondaries (any PDG, ADR 0014), and the DNA builder keeps standard gamma
models inside the region, so nothing in the format has to change; but the
photon contribution sets the required phantom width and makes the
"no primary record" fraction larger. The share of in-box dose from
photon-produced electrons at the chosen depth: not determined (needs a
stage-1 run).

**Electron spectrum at depth.** At a few cm depth the primaries have
slowed to a few MeV on average (the rule of thumb E(z) ~ E0 (1 - z/Rp),
Harder, is approximate) with a broad low-energy tail of delta rays and
degraded electrons. The fraction of in-box deposit made by electrons
above 1 MeV is the key number and is **not determined** here; it needs a
stage-1 run that bins the in-box deposit by the energy of the depositing
electron. Expect it to be the majority at shallow and mid depth.

**Electrons above 1 MeV crossing a micrometre box.** A 10 MeV electron
loses about 2 MeV cm2/g, so about 0.8 keV in 4 um: it crosses essentially
unslowed. With the current physics, inside the box such an electron is on
msc + Moller-Bhabha + SB (section 1b), and its continuous loss below the
region cut seeds **no chemistry**; the stage-2 G-values would be biased low,
silently, by roughly the share of in-box dose that this loss represents.
Options, none verified here:

1. Lower the DNA-region e- cut to the table's low edge (990 eV unless
   `/cuts/setLowEdge` lowers it): more delta rays go to DNA models, but the
   sub-cut part of the loss stays chemistry-free, and a large part of a fast
   electron's collision loss goes into secondaries below 1 keV.
2. A custom electron model above 1 MeV that samples the DNA ionisation and
   excitation of a fast electron: for example Born cross sections evaluated
   at min(E, 1 MeV) (the stopping power of water is nearly flat between 1
   and 10 MeV, close to minimum ionisation, so the track-structure of the
   inelastic channels changes little), with ELSEPA or GS for the angular
   deflection. This is project code, not Geant4; its validity is a physics
   question to check against the literature (not done here).
3. Accept the bias and report G-values only for the DNA-tracked part,
   with the >1 MeV continuous deposit counted separately.

A sub-MeV DNA treatment of the primary itself is not valid in Geant4 11.4.3
because the primary is above 1 MeV and the DNA models give it zero cross
section; the only valid sub-MeV part is its secondaries.

**Statistics per recorded primary.** Each 10 MeV crossing of a 4 um box
deposits under 1 keV on average (estimate above), against about 590 eV per
history now at 500 keV (ADR 0015 addendum, 7749 histories: 589 +/- 12 eV).
So the per-history deposit is similar, but at G ~ a few molecules per
100 eV a history yields of order ten species: chemistry tallies need many
histories, and 1 Gy in a 4 um cube (6.4 x 10^-17 kg, so 400 keV) needs about
500 such crossings. Stage-1 cost per primary will be much higher (5 cm
condensed-history track plus photons, many shells crossed), and the hit
fraction per primary at fixed pitch follows (box/P)^2 as at 500 keV. None of
these costs were measured.

## Could not determine

- The exact e- production threshold of a 0.7 mm cut in water (cut-table
  printout needed).
- The fraction of in-box dose deposited by electrons above 1 MeV, and by
  photon-produced electrons, at any depth for a 10 MeV beam (needs a run).
- Whether option 2 above (a capped-energy DNA model for fast electrons) is
  physically acceptable; no published validation was read.
- ESTAR values (range, radiation yield) were not re-fetched; cross-check
  before quoting.
- Stage-1 and stage-2 costs at 10 MeV.
