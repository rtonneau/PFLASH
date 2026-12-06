# radkin inputs: what the ODE and Gillespie modes accept, and what a Geant4-DNA coupling needs

Question: what does radkin take as input in its ODE (LSODA) and Gillespie (SSA) modes, in which units and formats, can it already take production terms that depend on time, dose rate or bulk composition, what would have to be added, which network and species names does it use, and how does it treat pH and O2.

Source read: local clone `C:\DEV\RUST\radkin`, branch `main`, commit `3721a08fa759e8a5fd2d56613bd98c53aba30bf8` (merge of PR #22), clean working tree, read-only. The GitHub repo `rtonneau/radkin` is public. All paths below are relative to that clone. Nothing was built or run: every claim comes from reading source and docs, so numerical behaviour was not tested here.

## 1. Short answer

- radkin's source term is a **G-value times a dose rate**, nothing else. Per species, `rate = yield [mol/L/Gy] x dose_rate(t) [Gy/s]`. The dose rate comes from a piecewise-constant **beam schedule** (constant, single pulse, pulsed, macro-pulsed). There is no generic time series input and no hook for a user-supplied production term in the shipped CLI.
- G-values are **static for a run**. They are looked up once from a LET table (Boscolo 2020) when the beam is selected, optionally scaled by a dose-rate factor evaluated once at the beam's **peak** dose rate. They do not follow the instantaneous dose rate, the time, or the bulk composition.
- The spatial/track modes (voxel RDME, IRT) take Geant4-DNA **molecule lists** as seeds, but they have **no beam source**. They cannot be driven by "G x dose rate" and there is no code path in the CLI that hands their end state to the homogeneous unit cell.
- Hence the "Geant4-DNA supplies effective yields, radkin integrates the long irradiation" coupling is **already expressible** for a constant or pulsed beam by writing the yields into the TOML, with two obstacles that need a small change (section 6): a beam must carry a `LET` inside 0.13 to 150 keV/um, and the LET table overwrites the config G-values of six species.
- Time-, dose-rate- or composition-dependent production needs new code (section 6). The nearest existing hooks are the library-level `y0` initial state and the `Beam` schedule.

## 2. Input channels

### 2.1 Run files

radkin reads **TOML** run files (`radkin run CONFIG --t-span START STOP`, `src/bin/radkin.rs:199-260`; `radkin voxel`, `radkin irt` take TOML too, `src/bin/radkin.rs:65-107`). Includes are resolved recursively and merged (`src/config/mod.rs:209-211`, `335-374`; merge rule `combine` `314-333`). Includes starting with `radiopyo/` or `radkin/` resolve to `data/` (`src/config/mod.rs:16`, `123-131`; `data/README.md:18`).

Sections read (`src/config/mod.rs:54-68`, `164-207`):

| Section | Content | Unit |
|---|---|---|
| `[parameters]` | `pH` (default 7), `force_cst_pH`, `temperature` (default 25 degC), `variable_GValues`, `species_order` (`src/config/mod.rs:214-257`) | pH unitless, degC |
| `[concentrations.fixed]` | species held constant (number or temperature polynomial) | mol/L (`src/config/mod.rs:58`) |
| `[concentrations.initial]` | initial concentration of a dynamic species | mol/L (`src/config/mod.rs:60`; read at `src/chemistry/env.rs:277-281`) |
| `[reactions.radiolytic]` | G-values | molecules per 100 eV (`src/config/mod.rs:62`; `data/CONFIG_PAPER_01.toml:53`) |
| `[reactions.acid_base]`, `equilibrium`, `k_reaction`, `constant`, `arrhenius`, `enzymatic` | network | M-1 s-1 (second order) |
| `[[beam.<type>]]` | beam, with optional `LET` and `label` | see 2.3 |

Any other key under `[concentrations]` is ignored with a warning (`src/config/mod.rs:191-197`). `solver = "ssa"` and the `[ssa]` table are read from the run file itself, not from its includes (`src/ssa/config.rs:31`, `docs/ssa.md:34-35`).

Output of a run is CSV and JSON: `concentrations.csv` in **umol/L** with `t` in s and dynamic species then fixed species as columns, plus `reaction_rates.csv`, `species_integrals.csv`, `production_<sp>.csv`, `consumption_<sp>.csv` and `run.json` (`src/output.rs:5-9`, `110-175`; `docs/lsoda.md:51-65`). A voxel run writes `.npy` snapshots, `yields.csv` and a `checkpoint.npz` (`docs/voxel.md:83-110`).

### 2.2 Initial concentrations

- Dynamic species start from `[concentrations.initial]`, else 0 (`src/chemistry/env.rs:277-281`, comment `data/reactions_biology.toml:11`). `SimEnv::initial_values` converts mol/L to umol/L (`src/chemistry/env.rs:312-318`).
- Fixed species (`[concentrations.fixed]`, plus H2O always) are constant and not integrated (`src/chemistry/env.rs:153-156`).
- **Not available from the CLI:** a full initial state vector. The library accepts `y0: Option<&[f64]>` in `UnitCell::run` (`src/unit_cell.rs:443-450`, `339-350`) and in `ChunkOptions.y0` (`src/unit_cell.rs:60`, `602`), in umol/L in the dynamic-species order. The CLI always passes `None` (`src/bin/radkin.rs:386-388`, `383`). So a "start from this Geant4/RDME end state" run needs the library or a CLI flag.
- Independent confirmation that this handoff was never built: the idea note `.work/idea/time-horizon-past-10us.md:11-13` says "Not checked: whether a handoff from the voxel state to the unit cell exists".

### 2.3 G-values and the beam

- Config G-values: `[reactions.radiolytic]`, # per 100 eV (e.g. `data/CONFIG_PAPER_01.toml:53-60`: e_aq 2.6, OH_r 2.7, H_r 0.6, H2 0.45, H2O2 0.7, H3O_plus 2.6). Converted to a rate constant in mol/L/Gy by `ge = G / e / 100 / N_A` (`src/chemistry/reactions.rs:46-48`), which implicitly takes 1 kg of water = 1 L (no density factor appears).
- Beam types (`src/physics/beam.rs:10-15`, parsed `434-567`): `constant` (`dose_rate`, `max_dose`, `start_time`, or `on_time`+`max_dose`), `singlepulse` (`dose_rate` plus `max_dose` or `on_time`), `pulsed` (`period` or `frequency`, with two of `dose_rate_peak`, `on_time`, `pulse_dose`, plus `n_pulse`, `max_dose`, `start_time`), `macro_pulsed` (period/on_time of the train, `micro_*` of the pulses, `dose_rate_peak`, `max_dose`). Units: Gy/s, Gy, s.
- `Beam::at(t)` returns either the peak dose rate or 0 (`src/physics/beam.rs:325-345`): a **square-wave** schedule. Nothing like a ramp, a measured profile or a user table.
- The ODE right-hand side reads the dose rate through `DoseRateSource` (`src/solver.rs:22-38`, call at `src/solver.rs:89`), then `rate_G = yield x dose_rate` (`src/kernel.rs:335-337`, `377-379`) is added to the species balance (`src/kernel.rs:400-404`). In chunked and single-pulse modes the dose rate of a chunk is the beam value at the chunk midpoint (`src/unit_cell.rs:160-167`).
- **LET is mandatory with a beam.** `UnitCell::from_config` selects the current beam through `use_beam`, which calls `BeamCollection::current_let`, an error when the beam has no LET (`src/unit_cell.rs:219-238`, `273-284`; `src/physics/beam_collection.rs:66-73`). The `LET` key of a beam table is read at `src/physics/beam_collection.rs:130`, `160`. The Boscolo table covers 0.13 to 150 keV/um and any LET outside is an error (`src/gvalues.rs:88-95`; `data/gvalues_from_Boscolo_2020.csv`, first data row 0.13 on line 2, last 150.0).
- **The LET table overwrites config G-values.** `change_let` calls `SimEnv::apply_let`, which, for every radiolytic species that has Boscolo data and is dynamic, replaces the config G by `spline(LET) x scale` (`src/unit_cell.rs:287-292`; `src/chemistry/env.rs:361-379`). The Boscolo species are e_aq, H_r, OH_r, H2, H2O2, H3O_plus (header of `data/gvalues_from_Boscolo_2020.csv`); H3O_plus takes the e_aq value, the table's own H3O_plus column is not used (`src/gvalues.rs:192-198`). Radiolytic G-values for any other species (e.g. a user "R_r", `data/reactions_biology.toml:18-19`) are left as configured.
- **Dose-rate factor.** With `variable_GValues = true`, G is multiplied by `0.97207704 x DR^-0.10972` (`src/consts.rs:66-69`, `src/gvalues.rs:184-190`), where DR is the beam's **peak** dose rate read when the beam is set (`src/unit_cell.rs:289`, `src/chemistry/env.rs:367-371`). It is computed once, not updated during the run. This fit is the radiopyo/Tonneau 2025 empirical GF(DR); its origin is not stated in the files I read.
- **Short beam-on spans.** The first `T_ZERO = 1e-7 s` of every beam-on span is not integrated; its radiolytic yield is added analytically (`src/unit_cell.rs:359-372`, `src/consts.rs:6-7`). Spans shorter than the minimum beam-on time (default 0.4 us, settable, `src/consts.rs:10-39`) are not integrated at all and are added analytically (`src/unit_cell.rs:396-426`).

### 2.4 Time-dependent sources: what exists

- `[[reactions.constant]]` with `reaction = "-> X"` and `k_value` is a **zero-order production** term (`src/chemistry/parser.rs:4`; `src/chemistry/reactions.rs:131`, `160-163`, `243`). Its rate is `k` times an empty product (`src/kernel.rs:267-273`), so it is constant in time and **independent of the dose rate** (it keeps producing when the beam is off). The kernel works in mol/L (`src/kernel.rs:428-446`), so `k_value` is in mol/L/s; I inferred that and did not run it. I found no example of this section in `data/` (grep over `data/*.toml`), so it is untested here.
- Pulse structure: fully supported through the four beam types above, in both LSODA (`src/unit_cell.rs:479-591`) and SSA (`src/ssa/schedule.rs:7-50`, which cuts the run into constant-dose-rate segments).
- Anything else (G as a function of time, of dose rate at the instant, or of composition; a tabulated dose-rate curve): **absent**. I searched `src/` for `radiolytic`, `dose_rate`, `source` and found no such hook; the only route is changing `Beam` or the kernel.

## 3. Gillespie (SSA) mode

- Selected by `solver = "ssa"` or `--solver ssa` (`src/bin/radkin.rs:35-51`). `[ssa]` keys: `volume` (L, required for a unit cell), `trajectories` (default 100), `seed`, `tau_leap`, `tau_epsilon`, voxel-only `rate_correction`, `background_run`, `[ssa.species_levels]` (`src/ssa/config.rs:3-17`, `106-127`; `docs/ssa.md:15-35`).
- **Same chemistry, same beam, same G-values as LSODA.** The propensity model is built from the same `SimMatrices` (`docs/ssa.md:109`; `src/ssa/model.rs:121-128`). Each G-value is a zero-order source with propensity `yield x dose_rate x N_A x V` that adds **one molecule** (`src/ssa/model.rs:185-197`, `src/ssa/exact.rs:79-105`; `docs/ssa.md:40-41`, `117`). The dose rate is piecewise constant between beam transitions (`docs/ssa.md:130-133`).
- So the SSA is **well-mixed and single-species-source**: there is no track structure and no spatial data in the unit-cell SSA. It is for small volumes and low doses, with the molecule count set by `N_A V` (1 molecule = 1.66 nmol/L for 1e-15 L, `docs/ssa.md:103`).
- Inputs are the same TOML; the beam and initial concentrations carry over. `--t-eval FILE` gives output times (blank-separated, `src/bin/radkin.rs:262-268`); default is 200 log-spaced times (`docs/ssa.md:49`). Output is ensemble mean in the LSODA layout plus `<species>_std` columns, and `run.json` (`docs/ssa.md:45-48`).
- Validated against LSODA at large counts (`docs/ssa.md:143-174`).

## 4. Spatial and track modes (what the Geant4-DNA link is today)

These are separate sub-commands and are what the README calls "Geant4 coupling": "Geant4 provides the track up to the end of the physico-chemical stage; radkin runs the whole chemical stage from there" (`README.md:30-32`).

- **Molecule seeds.** CSV with header `species,x,y,z[,event_id]`, positions in **nm**, `#` comments allowed (`src/voxel/seed.rs:4-14`). `[[voxel.seed]]` has `file`, `time` (s), optional `events`, `offset_nm`, `energy_ev` (the deposited energy, which enables G(t)) (`docs/voxel.md:45-50`). `tools/compare_geant4.py:5-7` reads a Geant4 yields CSV with columns `t,species,G` (time in s, G per 100 eV).
- **Geant4 name mapping** is built in: 30 aliases from both the `GetName()` form (`e_aq^-1`, `°OH^0`, `H3O^1`, `H_2^0`, `HO_2°^0`, `O_2^-1`, ...) and the user-ID form (`e_aq`, `°OH`, `H3Op`, `OHm`, `HO2°`, `O2m`, `Om`, `Oxy`, ...) (`src/voxel/seed.rs:26-61`); extra aliases and an `ignore` list go in `[voxel.geant4]` (`docs/voxel.md:41-43`). A seed species that is neither aliased nor a radkin label is a fatal config error (`src/voxel/seed.rs:194-201`, `src/irt/sim.rs:63-69`).
- **No beam source here.** The voxel reaction step is documented as having "no beam source" (`src/voxel/reaction.rs:2`) and an IRT configuration containing a `[beam]` is rejected: "its molecules come from seeds, not from G-values" (`src/irt/sim.rs:196-199`). The multi-track idea notes plan to emulate dose rate by injecting many seeds at random times and offsets, "no new machinery is needed" (`.work/idea/multi-track-dose-rate-experiment.md:11`), but that experiment is only captured, not done.
- **Chain.** IRT (from 1 ps) can hand over to the RDME grid at a handover time (`docs/irt.md:222-239`, `README.md:44-45`). IRT assumes independent tracks and radkin states the validity limit: "Tracks overlap before any practical handover above about 1e7 Gy/s" (`docs/irt.md:20`), and the multi-track and aerated results "have no reference at the particle level yet" (`docs/irt.md:365-369`). One handover time per run (`docs/irt.md:381-382`).
- **Handoff to the homogeneous cell: not implemented.** `radkin voxel` writes `checkpoint.npz` (state in umol/L, shape `(n_species, nz, ny, nx)`, `docs/voxel.md:108-110`), but the only consumer of checkpoints is `radkin voxel --resume` (`src/bin/radkin.rs:93-107`). Nothing converts a grid or a molecule list into a `UnitCell` `y0`.

## 5. Network, species names, pH and O2

### 5.1 Networks shipped in `data/`

| File | Content |
|---|---|
| `data/advanced_water_radiolysis.toml` | radiopyo base water + O2 network, with `[reactions.radiolytic]` (`data/advanced_water_radiolysis.toml:11-17`) |
| `data/CONFIG_PAPER_01.toml` | Tonneau et al., Phys. Med. Biol. 70 235021 (2025) chemistry: pH 7, `force_cst_pH = false`, `O2 = 52e-6` initial, acid-base and equilibrium blocks (`data/CONFIG_PAPER_01.toml:43-114`), `k_reaction` list from line 118 on |
| `data/tonneau_2025.toml` | includes `CONFIG_PAPER_01.toml`, sets `variable_GValues = true` and a 30 Gy single pulse at 1e7 Gy/s, LET 0.56 keV/um (`data/tonneau_2025.toml:14-23`) |
| `data/config_Labarbe.toml` | includes `advanced_water_radiolysis` and `reactions_biology` (biology solutes), beam constant 1e7 Gy/s, 10 Gy, LET 0.201 (`data/config_Labarbe.toml:1-12`) |
| `data/chem_g4.toml` | Geant4-DNA option3 reaction table exported from a Geant4 run, with `irt_type` full/partial; used by the IRT stage (`data/chem_g4.toml:1-10`; `tests/data/irt/README.md`) |

### 5.2 Species names (radkin labels) and Geant4 mapping

I extracted species by parsing the reaction strings of the TOML files (a small script outside the repo, not radkin itself): `advanced_water_radiolysis.toml` and `CONFIG_PAPER_01.toml` each give 16 labels, of which H2O is the constant solvent, hence **15 dynamic species** (matches `docs/ssa.md:146`): `e_aq`, `H_r`, `OH_r`, `H3O_plus`, `OH_minus`, `H2`, `H2O2`, `HO2`, `HO2_minus`, `O2`, `O2_minus`, `O_minus`, `O3`, `O3_minus`, `HO3`. `chem_g4.toml` swaps `HO3` for `O_atom`.

| Geant4-DNA (`GetName()` form) | radkin |
|---|---|
| `e_aq^-1` | `e_aq` |
| `H^0` | `H_r` |
| `°OH^0` | `OH_r` |
| `H3O^1` | `H3O_plus` |
| `OH^-1` | `OH_minus` |
| `H_2^0` | `H2` |
| `H2O2^0` | `H2O2` |
| `HO_2°^0`, `HO_2^-1` | `HO2`, `HO2_minus` |
| `O_2^0`, `O_2^-1` | `O2`, `O2_minus` |
| `O_3^0`, `O_3^-1` | `O3`, `O3_minus` |
| `O^-1`, `°O^0` | `O_minus`, `O_atom` |

(`src/voxel/seed.rs:30-61`.) `HO3` has no Geant4-DNA counterpart (`src/voxel/config.rs:26-28`, `45`), which matters because Tonneau 2025 uses it; the PFLASH `Tonneau2025` Chemistry adds HO3 as an extra molecule, so the names can be matched there. Geant4's `H2O^0`/bulk entries are deliberately not aliased and must be ignored (`src/voxel/seed.rs:349`, `docs/voxel.md:42`).

### 5.3 pH

- `pH` is an **initial condition**, not a buffer. With `force_cst_pH = false` (default), `H3O_plus` and `OH_minus` are dynamic species starting at `10^-pH` and `10^(pH-14)` mol/L and evolve through the acid-base and equilibrium reactions of the network (`src/chemistry/env.rs:157-169`, `src/config/mod.rs:218-227`).
- With `force_cst_pH = true` they are fixed (`src/chemistry/env.rs:159-165`). A radiolytic G on a fixed species is dropped, both in the ODE and the SSA (`src/matrices.rs:239-246`, `src/unit_cell.rs:303-310`), so the H3O_plus G has no effect in that case.
- There is no phosphate or other buffer in the shipped networks (I found none in `data/*.toml` beyond water and the `reactions_biology.toml` solutes); an experimental buffer would be added as species and reactions in the TOML.
- radkin's H3O_plus G is set equal to e_aq's G for charge balance (`src/gvalues.rs:192-198`); a Geant4 yield for H3O+ would need to match that to keep the solution neutral. I did not find a charge-balance check in code.

### 5.4 O2

- O2 is a normal **dynamic species**: initial value from `[concentrations.initial]` (e.g. 52e-6 mol/L, `data/CONFIG_PAPER_01.toml:47-48`; 50e-6 in `data/reactions_biology.toml:12-13`), consumed by e_aq, H and produced by the O2 network. Putting O2 under `[concentrations.fixed]` instead holds it constant (`src/chemistry/env.rs:153-155`).
- I found **no gas exchange or reoxygenation term** anywhere in `src/` or `data/` (grep for exchange, gas, Henry). With a dynamic O2 in a closed cell, FLASH-type O2 depletion is modelled without replenishment; the paper-run docs note pO2 mapped to concentration by `[O2] = pO2[%]/100 x 1.3e3 umol/L` in the original Python driver, not in radkin code (`data/tonneau_2025.toml:9-11`).
- Geant4-DNA IRT (option3) cannot scavenge O2, so aerated runs have no particle-level reference (`.work/idea/geant4-uhdr-multi-track-reference.md:14`; `docs/irt.md:365-369`). The PFLASH project's `Tonneau2025`/`PureWater` Chemistries with bulk O2 are what provide a Geant4-side reference.

## 6. What would have to be added for time-, dose-rate- or composition-dependent production

Ordered from least to most invasive. These are proposals from reading the code, not tested.

1. **Constant effective yields from Geant4-DNA (works with config only, after a small fix).** Put the Geant4-DNA yields in `[reactions.radiolytic]` and a `constant` or `pulsed` beam with the real dose rate. Two blockers:
   - a beam without `LET` is rejected (`src/physics/beam_collection.rs:66-73`); and
   - with a LET, the six Boscolo species get overwritten (`src/chemistry/env.rs:372-377`).
   Needed: an option such as "no LET table" or `use_config_gvalues = true` that skips `apply_let` and does not require `LET`. The `strict-use-beam-let` idea (`.work/idea/strict-use-beam-let.md`) already points at the LET-handling question. Species Geant4 produces that radkin G-values do not cover (HO2, O2-, O3-, ...) work already, since `[reactions.radiolytic]` accepts any dynamic species (`src/chemistry/env.rs:270-276`).
2. **G-values that depend on dose rate and time (piecewise).** The dose-rate factor is fixed per beam (`src/unit_cell.rs:289`). To make G follow the instantaneous dose rate, the kernel's `yields` vector (`src/matrices.rs:235-246`, `src/kernel.rs:335-337`) must become a function of `(t, dose rate)`, or the run must be chunked and `change_let`/`apply_let` re-applied per chunk. The chunked runner already cuts at beam transitions and can start each chunk from the previous state (`src/unit_cell.rs:594-631`), so a per-chunk G table is the least invasive route. The SSA would need the same, since it builds its sources once from `mat.radiolytic` (`src/ssa/model.rs:185-197`).
3. **Dose-rate-dependent G from a Geant4-DNA table.** Replace the analytic `GF_A x DR^GF_B` (`src/gvalues.rs:184-190`) with an interpolated table `G_s(DR)` (and `LET`) read from CSV. radkin already has the CSV loader and quadratic spline for the LET table (`src/gvalues.rs:140-177`), so a second axis is an extension, not a new component.
4. **Composition-dependent G (for example G(O2), because O2 scavenges the track chemistry).** Needs `G_s(c_O2, DR, ...)` evaluated in the right-hand side (`src/kernel.rs:428-446`) from the current state. This is new code: nothing today reads the state when computing the source. The cheap approximation is to chunk in time and update G between chunks from the end-of-chunk concentrations.
5. **Arbitrary dose-rate history.** Add a `Beam` kind backed by a table of `(t, dose_rate)` rows. `Beam::at`, `make_matrix`, `time_at_max_dose` and `transitions` (`src/physics/beam.rs:325-420`) are the surface to implement; `make_matrix` already returns `[time, dose rate]` rows, so a tabulated beam could generate them directly, and both LSODA (chunk cuts) and SSA (`beam_segments`) consume exactly that.
6. **Handoff from a Geant4/RDME end state.** Expose `y0` in the CLI (for example `--y0 FILE`, species in umol/L), and, for the voxel path, a converter from a `checkpoint.npz` or snapshots to a well-mixed `y0` (volume-average per species). The library entry point already exists (`src/unit_cell.rs:443-450`).
7. **Other.** A direct input of the energy deposited per pulse and the Geant4 box mass would let radkin compute the dose itself; today radkin takes the dose rate only (`src/physics/beam.rs:19-31`), and the water density is hardcoded as 1 kg/L through `ge_to_kr` (`src/chemistry/reactions.rs:46-48`).

## 7. Compatibility notes for the coupling design

- **Units.** radkin: G per 100 eV, dose rate Gy/s, concentrations mol/L in the config and umol/L in outputs and `y0`, time in s, positions in nm, rate constants M-1 s-1 (second order) or s-1 for first order with water. Geant4-DNA in PFLASH writes counts and G-values per 100 eV with time in ns/ps depending on the product, so a unit conversion step is needed; I did not check PFLASH's output columns against radkin's here.
- **Which Geant4-DNA time to take the yield at.** The Tonneau 2025 radkin chemistry in `data/` acts from t = 0 of the run and its paper ODE started at 100 ns (see the PFLASH `CLAUDE.md` description of `Tonneau2025Reactions.cc`); radkin's own beam model skips `T_ZERO = 100 ns` of each beam-on span and adds its yield analytically (`src/consts.rs:6-7`, `src/unit_cell.rs:372`). Yields exported from Geant4 should therefore be the values at about 100 ns or later, consistent with the network that follows. This is a design choice, not something radkin enforces.
- **Reaction network consistency.** radkin's `CONFIG_PAPER_01.toml` network is the one the PFLASH `Tonneau2025` Chemistry reproduces (73 reactions per the PFLASH CLAUDE.md). I did not diff the two rate tables here.
- **Reproducibility.** radkin's SSA streams are seeded ChaCha8 and platform independent (`docs/ssa.md:135-141`).
- **Validity range stated by radkin for the Geant4 coupling:** IRT per-track independence is limited to roughly 1e7 Gy/s; higher dose rates need an earlier handover or are out of scope (`docs/irt.md:20`, `.work/idea/dose-rate-range-from-box.md:11-13`).

## 8. What I could not determine

- Whether the `constant` (zero-order) reaction section runs correctly end to end; I read the code path but did not run it and found no example in `data/`.
- The origin and range of validity of the `0.972 x DR^-0.1097` dose-rate factor: the files I read only call it a fit shipped by radiopyo (`data/CONFIG_PAPER_01.toml:1-10`, `src/consts.rs:66-69`). The radiopyo repository was not read.
- The Python binding mentioned in `.work/changelog/2026-11-13__python-binding-hooks.md` is in radiopyo, not in this repo; I did not look at it, so any hook it adds is not covered.
- Whether radkin conserves charge when G-values are replaced by Geant4 yields; no check found in the code I read.
- Whether PFLASH output tables map one-to-one onto the `[reactions.radiolytic]` species and units; not compared.
- The behaviour of the SSA and LSODA on the actual 200+ kGy workload (stiffness, run time): `docs/perf/` holds timings but I did not read them.
- radkin's remote `origin/main` may be ahead of the local clone (no fetch was done); the facts above are for commit `3721a08`.
