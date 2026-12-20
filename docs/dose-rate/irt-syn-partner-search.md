# Faults of IRT_syn over long times in Geant4 11.4.3, and how `history` corrects them

Written 2026-12-20 as the starting point of a dedicated study. Geant4 itself is not changed: every correction is in
`examples/dose-rate-study` (PR 18). File names without a path are in
`source/processes/electromagnetic/dna` of Geant4 11.4.3.

**Status of the numbers:** they come from short debugging runs started by hand, outside `g4-study`. They show the faults and guided
the corrections, but must be produced again as Study runs before being published.

## Summary

Five faults, in two groups. The second group is what makes reactions **between molecules** too slow.

| # | Fault | Where | Effect | Correction in `history` |
|---|---|---|---|---|
| A1 | Acid-base reactions of type 6, 7, 8 fire only while a `G4ChemEquilibrium` is on | `G4DNAScavengerProcess.cc:192` | HO2/O2-, H2O2/HO2-, OH/O- never follow the pH here | all bulk reactions are type 0 |
| A2 | One bulk partner is picked first, then the time is drawn with that partner's rate, not the total | `G4DNAScavengerProcess.cc:186`, `:221` | partners of similar rate act too slowly | one process per bulk reaction |
| B1 | After a reaction with H3O+, OH- or H2O of the bulk, the interaction flag is cleared | `G4DNAScavengerProcess.cc:377` | the new molecule gets no partner | `ResamplingScavengerProcess` |
| B2 | Partners are searched only within 0.5 um, the distance for 1 us, and the search is not repeated | `G4DNAIndependentReactionTimeStepper.cc:63`, `:134`; `G4IRTUtils.cc:41` | about 30 % too few reactions over 1 ms | `PartnerSearchClock` |
| B3 | The step ends early when a molecule of the *next* reaction may reach a wall | `G4ChemReboundTransportation.cc:214` | that reaction is often lost | `UnlimitedReboundTransportation` |

A1 depends on use: this program does not list the bulk reactions in the reaction table, which the equilibrium needs. B1 was minor while A1 hid the conversions;
correcting A1 alone made it dominant. B3 only concerns boxes with reflecting walls.

## B1. Products of bulk reactions get no partner

The stepper samples all pairs again only when `G4Scheduler::IsInteractionStep()` is true. `G4DNAScavengerProcess::PostStepDoIt`
sets the flag to false when the partner is H3O+(B), H2O or OH-(B). The new molecule is tracked but
is in no sampled pair, until another event sets the flag.

Evidence: with 2000 OH placed evenly, reactions between molecules stopped completely in some runs (one at 0.08 ms,
never to restart) while the bulk conversions went on. A trace of the stepper showed no new sampling after conversions.

Correction: call the Geant4 method, then set the flag again if the reaction made a tracked molecule.

## B2. The search is short-sighted and not repeated

`G4IRTUtils::GetRCutOff()` uses a fixed 1 us, giving 0.5 um. A pair further apart is never considered unless the search is
repeated. Over 1 ms molecules diffuse by micrometres, so distant partners are missed.

Correction: a process on every molecule proposes the next multiple of `partnerSearchUs` (default 1 us). It does nothing to the
molecule, but the step counts as an interaction, so all pairs are sampled again.

## B3. Reactions near a wall are lost

`G4ChemReboundTransportation` gives a time limit to the two molecules of the first reaction in the list, and only to them: a random time to reach
a wall. If it is shorter than the reaction time, the step stops there, the list is cleared and the pair is drawn again. The interruption is
tied to the pending reaction, so reactions are rejected selectively.

Evidence (355 runs, 100 OH + 100 O2-, 10 ms): 10 150 reactions expected from the actual positions, 10 114 drawn, 9 511 carried out (94 %).
In a second trace (120 runs), 196 of 3 453 due reactions (5.7 %) were cut short by an earlier step. The trace did not name the process directly:
the limit was identified by reading the code, and confirmed because removing it closes the gap (0.909 to 0.979 below).

Correction: remove the limit. Moves are still reflected by `BouncingAction`.

## Check against the exact solution

Molecules placed evenly in the 4 um box, UhdrExample, pH 7, no O2. OH + O2-: 1.07e10 /M/s; OH + OH: 5.5e9 /M/s with rate = k [A][A], two OH lost.

**1000 OH + 1000 O2-, 1 ms, 10 runs.** OH left; the rate equations give 624.

| Program | Fast | Full | Legacy |
|---|---|---|---|
| Before B1 to B3 | 735 ± 6 | 932 ± 13 | 730 ± 5 |
| B1 corrected | 735 ± 4 | 633 ± 3 | – |
| B1 + B2 (1 us) | 631 ± 6 | 631 ± 4 | – |
| B1 + B2 + B3 | 633 ± 4 | not run | – |

`Full` alone seems right with B1 only because its many conversions repeat the search.

**100 OH + 100 O2-, 10 ms.** OH reacted, divided by the exact value (Gillespie; 37.5 of 100 react).

| Program | Fast | Full |
|---|---|---|
| B1 + B2, search every 3 us | 0.899 ± 0.013 | – |
| 1 us | 0.909 ± 0.014 | 0.959 ± 0.013 |
| 0.3 us | 0.973 ± 0.011 | – |
| 0.1 us | 1.002 ± 0.013 | – |
| B1 + B2 + B3, 1 us | **0.979 ± 0.007** (400 runs) | **0.987 ± 0.010** (200 runs) |

**Independent model** (`scripts/mc.py`, no Geant4 code) of the same method, same case:

| Search interval | Without wall reflections in the pair probability | With |
|---|---|---|
| 3 us | 0.952 ± 0.003 | 0.998 ± 0.003 |
| 1 us | 0.978 ± 0.004 | 0.999 ± 0.004 |
| 0.3 us | 0.987 ± 0.007 | 0.998 ± 0.008 |

So the corrected program behaves as the method should, and the last 2 % comes from partners reflected by the walls.

Checked and found correct: the neighbour search (at least 99.6 % of partners found within 100 nm, all of them beyond), the inverse error function, and the diffusion
(reactions expected from the positions are 0.967 of a uniform mixture, as the missing reflections predict).

## Cost

0.1 Gy, 21 % O2, UhdrExample, before the B3 correction, several runs at once: fast 15, 3.5 and 6 min at 1, 1e3 and 1e6 Gy/s; full 86, 20 and 23 min.

## What is affected

- All earlier `history` studies beyond about 1 us (they ran as `legacy`). The size of the change on their H2O2 yields is not measured.
- `examples/phase-space-source` (`phsp-replay`) has A1 and A2 in its own chemistry, not corrected. B1 to B3 were not checked there.
- Whether the Geant4 examples, the main PFLASH program or other Geant4 versions show B1 to B3 is **not tested**.

## Questions for the dedicated study

1. Do B1 and B2 change the results of the Geant4 UHDR and scavenger examples, and up to which time is the default safe?
2. Are the faults present in other Geant4 versions, and already known to the Geant4-DNA developers? Search before reporting them.
3. Is B1 a deliberate speed choice (the code comment says "these scavengers are not changed")?
4. Can the wall reflections be added to the pair probability (image positions), allowing a longer search interval?
5. Which interval is enough for each concentration? Repeat the tables for Tonneau2025, e_aq reactions, other pH and 21 % O2 with all corrections.
6. How much do the earlier H2O2 results change?

## Files

- Corrections: `examples/dose-rate-study/include/PartnerSearch.hh`, `src/PartnerSearch.cc`, `src/PureWaterChemistryList.cc`, `src/DrsPhysicsList.cc`.
- Permanent tests: `HistoryUniform-full`, `HistoryUniform-fast`, `HistoryAcidBase*`.
- `irt-syn-partner-search/scripts`: packet generators (`make*.py`), analyses (`an*.py`), independent model (`mc.py`, result `mc.txt`), and
  `trace.patch`, the diagnostics added to `history`. They are kept as used, with local paths.
