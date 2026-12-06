# Implementation Plan

**Session:** phase-space-source
**Date:** 2026-11-26T21:10:00.671Z
**Estimated effort:** 3-4 days

## Strategy

Build `examples/phase-space-source/` bottom-up. First a Geant4-free core (record format, writer/reader, global history numbering and ranges, per-history seed derivation, lattice fold) with unit tests. Then stage 1 (`phsp-record`) writes real files with that core. Then stage 2 (`phsp-replay`) replays them, physics only, which already allows the energy and repeat checks. Then the copied PureWater chemistry is added to stage 2. Last, the four acceptance checks run end to end and the results and defaults go into the README. No blocker: the region activation (`G4EmParameters::AddDNA(region, "DNA_Opt2")` + `G4EmDNAPhysicsActivator`) and the boundary-crossing pattern (`preStep->GetStepStatus() == fGeomBoundary`, Geant4 example `dna/phasespace`) exist in 11.4.3 and were checked in the source.

## Tickets Overview

- **Ticket 1:** Example skeleton + Geant4-free phase-space core (binary format, writer/reader, history numbering/ranges, seed derivation, lattice fold) + `phsp-dump`, with unit tests.
- **Ticket 2:** Stage 1 `phsp-record`: phantom + DNA layer + scoring box(es) (single or lattice), condensed + DNA_Opt2 region physics, GPS beam, inward-crossing recording, per-history in-box deposit, deterministic MT write; smoke test.
- **Ticket 3:** Stage 2 `phsp-replay`, physics only: DNA box world (kill on exit), phase-space source over an ordered file list and a range, per-history reseed, per-history CSV + `Manifest.json`; energy and repeat smoke tests.
- **Ticket 4:** Stage 2 chemistry: copied PureWater network + pH buffer + optional dissolved O2 + end time, IRT_syn; pre-chemical counts per history and species G(t) output; chemistry-variant smoke test.
- **Ticket 5:** Acceptance runs (energy, repeat, lattice vs single box, chemistry variant) with a check script, defaults for shell thickness and pitch, README and PFLASH docs pointers.

## Sequencing Rationale

Tickets 2 and 3 both depend on the file format and numbering of ticket 1, and ticket 3 needs files written by ticket 2. Chemistry (ticket 4) sits on a working physics replay, so a chemistry problem cannot hide a replay bug, and the repeat check of ticket 3 shows the physics is deterministic before chemistry draws random numbers too. Ticket 5 needs everything and only measures and documents.

## Risks & Mitigation

- **Risk:** The stage-1 DNA_Opt2 region (activator) and stage-2 `G4EmDNAPhysics_option2` constructor build slightly different models (e.g. gamma processes, upper energy limits), so the energy check fails for a physics reason, not a bug. → **Mitigation:** compare the process lists of both stages for e- in the box (`/process/list`, `/particle/process/dump`) in ticket 3; if they differ, use the activator in stage 2 too or record the difference in the README.
- **Risk:** A DNA layer over the whole phantom width (lattice mode) makes stage 1 slow. → **Mitigation:** the layer is only box + 2 x shell thick; measure time per primary in the ticket-2 smoke; the shell thickness and the layer's lateral extent are macro settings.
- **Risk:** Geant4-DNA chemistry with many primaries in one event (all records of a history) misbehaves. → **Mitigation:** smoke-test a multi-record history in ticket 4 and check the pre-chemical counts against the physics-only run.
- **Risk:** Per-history reseeding in `GeneratePrimaries` is overridden by Geant4 MT event seeding. → **Mitigation:** reseed inside `GeneratePrimaries` (after the worker has seeded the event) and prove it with the 1-thread vs 2-thread bit-identical check in ticket 3.
- **Risk:** `assert` is compiled out in RelWithDebInfo (the only safe build type against the release install). → **Mitigation:** tests use a `TestCheck.hh` macro that is active in every build type, as `examples/dose-rate-study` does.

## Assumptions

- Stock Geant4 11.4.3 at `${G4_ROOT}`; the example builds RelWithDebInfo only (a Debug build crashes on the first `G4String` against the release install, see `examples/dose-rate-study/README.md`), in `examples/phase-space-source/build/`, and ctest runs there.
- The example copies the code it needs (PureWater builder, ChemistryTypes, JsonWriter/DataNode) and links nothing from PFLASH `sim` or the other examples.
- Examples are not listed in `docs/explorer/architecture.json` (dose-rate-study is not), so `ExplorerCheck` is not affected.
- Smoke and acceptance outputs go to `.scratch/tests/2026-11-26__phase-space-source/`; none are Study runs.
