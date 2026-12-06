# What running on pristine Geant4 11.4.3 costs a multi-track dose-rate code

Research note, 2026-12-06. Question: a new code will superpose many electron tracks in one shared
IRT_syn chemistry on **pristine** Geant4 11.4.3 (no kernel patches). What does PFLASH's own
evidence say is lost without patch 2, can the application replace it, and which other kernel
issues must be worked around?

Sources are this repository's files (paths relative to the repo root) and the Geant4 11.4.3 source
(`${DEV_DIR}/GEANT4/geant4-v11.4.3-source`, `source/processes/electromagnetic/dna/` shortened to
`dna/`). Where a point is my reading of kernel source rather than a PFLASH measurement, it says so.

## 1. What is lost without patch 2 (source contact)

### The mechanism (kernel source)

In `dna/models/src/G4DNAIndependentReactionTimeStepper.cc`, `CalculateStep` trials a pair already
inside its reaction radius only when the scheduler's global time equals its start time
(lines 166-173): `if (GetGlobalTime() == GetStartTime()) { if (P > rand) fSampledMinTimeStep = 0; }`.
A pair at distance >= Reff gets a first-encounter time instead (lines 174-180). The start time is
set once, `fStartTime = fTrackContainer.GetNextTime()` (`dna/management/src/G4Scheduler.cc:321`),
with no setter (`G4Scheduler.hh:333` has only the getter). So a molecule injected later as a
delayed track that lands inside Reff of an existing molecule (a **new-old contact**) is never given
the contact trial. Two-sided defect, as recorded in
`docs/dose-rate-pulse-study/geant4-issues.md:77-109`:

- new-old contacts at a later activation are never trialled;
- the first packet, already trialled at capture, is trialled again at the history start time
  (measured in poisson-track-irt: 4.80 +- 0.27 extra reactions per first packet, 64 packets,
  10 keV e-; `docs/adr/0010-poisson-track-irt-stock-build.md`, item 4). Patch 2 keeps the start-time
  condition intact (`patches/geant4/11.4.3/timed-injection/README.md`, "The original startup contact
  condition remains intact"), so this second half is **not** fixed by patch 2 either.

Kernel-reading remark (not measured by PFLASH): in the in-contact branch off the start time,
`fSampledMinTimeStep` is left unchanged and `CheckAndRecordResults(fSampledMinTimeStep, utils)` is
still called (line 186; `fSampledMinTimeStep` is set to `DBL_MAX` only once per `CalculateStep`,
line 82). The pair is therefore recorded with whatever time the previous partner of track A set, or
`DBL_MAX` (`AddReaction(reactionTime + globalTime, ...)`, line 257). So "never trialled" may in
practice mean "scheduled at an unrelated time or never". This was not tested.

### Measured size of the effect

**Fixture (sufficiency):** old e-aq at 1 ps, new e-aq 0.01 nm away at 1.001 ps, P = 1: 0/20 new-old
reactions on stock, 20/20 with patch 2. Old-old contact at the start time: 20/20 on both
(`docs/dose-rate-pulse-study/patch-necessity.md:43-50`).

**Real histories (necessity), 500 keV e- packets, 4 um reflecting box, 0.1 Gy, 10 realizations
per kernel, kernels `all` (patches 1+2+3) vs `all-2` (patches 1+3)**
(`patch-necessity.md:52-78`, `145-200`):

| Dose rate (Gy/s) | Activations (10 hist.) | New-old contacts, all / all-2 | Max abs z, G(beam-off) | Verdict |
|---|---|---|---|---|
| 0.1 | ~65 per history | 1 event in 10 histories (patched) / 0 | < 1.5 (all species) | barely shown |
| 10^4 | 658 | 0 / 0 | 1.94 (•O) | not demonstrated |
| 10^5 | 667 | 0 / 0 | 2.12 (O2-) | not demonstrated |
| 10^6 | 648 | 0 / 0 | 1.52 (O-) | not demonstrated |
| 10^7 | 664 | 0 / 0 | 1.03 (O-) | not demonstrated |
| 10^8 | 668 | 0 / 0 | 3.20 (O-) | not demonstrated |

Pooled over the five rates (50 histories per kernel), G(beam-off) `all - all-2` per 100 eV with z:
H2O2 +0.012 (0.68), H3O+ +0.004 (0.05), e-aq +0.010 (0.10), •OH -0.008 (-0.07), H• -0.005 (-0.60),
H2 -0.002 (-0.14), OH- -0.010 (-0.37), O- +0.003 (0.98), •O -0.007 (-1.92)
(`patch-necessity.md:172-178`). The single |z| > 3 (O- at 10^8 Gy/s) has no contact behind it and is
read as a fluctuation (1 of ~80 tests).

At 10^4 and 0.1 Gy/s, `all - all-2` deltas (`patch-necessity.md:209-215`): e-aq -0.016 / -0.001,
•OH -0.012 / +0.001, H2O2 +0.009 / +0.007, H2 +0.014 / +0.018, H• +0.009 / +0.001; every |z| < 2.
Standard errors are not tabulated per cell in that file, only the z values.

Earlier stock-vs-patched comparison in poisson-track-irt (two 10 keV packets, 10 ns apart,
256 histories): 0 DIFFERENT rows of 1552; largest effect stock O- about 10 % below patched at 1-3 ms
(1.4-1.8 molecules of 12-17), INCONCLUSIVE; 0 new-old contacts in 128 + 320 stock histories, but the
positive control (duplicated packet, 5 nm, 1 ns) gives 10 stock pairs
(`docs/adr/0010-poisson-track-irt-stock-build.md`, items 3 and 5).

**Dose rate above which it is detectable:** none found. Contacts are zero from 10^4 to 10^8 Gy/s at
0.1 Gy. The files estimate about 1 contact per 10^4 activations at ~4000 live molecules in
(4 um)^3, Reff ~0.1-0.5 nm (`patch-necessity.md:72-76`), and conclude that a demonstration needs
more activations per history (larger dose or box), not a higher rate (`patch-necessity.md:179-183`).
Contact frequency scales with live-molecule density times activations, so it grows with dose and
with how much survives between tracks; no measured threshold exists. Caveats: 10 realizations,
0.1 Gy only; z tests the means, not rare events (`patch-necessity.md:217-229`).

**ADR 0013 decision:** patches 1 and 3 are dropped for future kernels; patch 2 was kept
(`docs/adr/0013-drop-patches-1-and-3.md`). The later studies
(`docs/dose-rate/dose-rate-phsp-500keV.md:13-14`, `dose-rate-phsp500-10um-1Gy.md:17`,
`dose-rate-stops-1us.md:19-22`) nevertheless run on the stock kernel (`sourceActivation false`) and
do not count new-old contacts; they make no statement on what patch 2 would change.

### The stock-vs-p2 250 keV study

`2026-11-26__dose-rate-250keV-stock-vs-p2` is listed **running** (`docs/studies/INDEX.md:15`). Its
report `docs/dose-rate/dose-rate-250keV.md` does not exist in this repo or its git history. On disk
(`${STUDIES_ROOT}/PFLASH/2026-11-26__dose-rate-250keV-stock-vs-p2/`): the `README.md` case table
(updated 2026-11-27) shows the library analyzed and all 50 stock/p2 runs (5 rates x 2 kernels x 5
reps) as "submitted, waiting for sync"; every run directory holds an `output/` with `ledger.json`,
`species.csv`, `reactions.csv`, `activations.csv` and `species_age.csv` (ledgers report
`sourceActivation` false for stock, true for p2), but `analysis/` has only `library-merge/`.
So the runs appear to have produced data, but the study is neither synced nor analysed:
**it shows nothing yet.** I did not analyse the raw outputs.

## 2. Can the application do patch 2's job without touching the kernel?

### What PFLASH tried

- **ADR 0010 stock build of poisson-track-irt (2026-11-10, reverted 2026-11-14).** Startup contacts
  were resolved at capture (packet taken after the zero-time steps at 1 ps); the first packet's
  second trial was suppressed by a **Probability gate** (`StartTrialGate`: every
  `G4DNAMolecularReactionData` probability set to 0 around `chemistry->Run()`, exact bits restored,
  safe only because `GetProbability()` has no other IRT_syn reader,
  `G4DNAIndependentReactionTimeStepper.cc:170`); coincident molecules were refused at capture and
  injection; new-old contacts were only **measured** by a diagnostic (`newOldContacts.pairs`,
  optional failure `PTIRT_NEW_OLD_CONTACTS`), not trialled
  (`docs/adr/0010-poisson-track-irt-stock-build.md`).
- **Why reverted:** "because new-old contacts stay untrialled and are only measured"
  (`docs/dose-rate-pulse-study/geant4-issues.md:103-105`). The ADR's own status note says only that
  PR #4 was reverted and the example again requires the patches.
- **Rejected alternatives** (ADR 0010, "Rejected options"): subclassing or copying kernel classes
  (octree finder singleton split between exe and DLL, thread-local accessors fail on Windows; issue 12,
  `geant4-issues.md:251-255`); an inert O3 sentinel 1e-6 ns before the first packet (works, 307 -> 0
  zero-time reactions, but extra stage, exemptions, extra random numbers); setting the start time
  (no setter); H2O, (B)-species or NoneM sentinels (fail or rejected).
- **Renamed executable-side adapter of the stepper** (2026-11-06): failed the packet-cluster
  baseline (e-aq difference 928, CI [655, 1201] vs margin 201); traced to an exe/DLL finder-state
  split (`docs/dose-rate/recurring-chemistry-sources.md:44-48`, `139-165`). This is why the fix
  became a DLL patch.

### Is an application-side equivalent feasible? (assessment; not tried by PFLASH)

The files contain no attempt at application-side trialling of new-old contacts. Constraints the
files and kernel source impose on one:

1. **Finding the contacts.** Calling `G4ChemicalMoleculeFinder::Instance()` from the executable is
   exactly what failed on Windows (issue 12): the executable gets its own template instance, not the
   DLL's. A self-contained neighbour search over the live tracks (own grid, own positions) avoids
   that; the ADR 0010 diagnostic already computed new-old pairs this way at each activation
   (item 3), so the detection half exists in git history (commit `e925b0d`, per
   `geant4-issues.md:138-141`).
2. **Doing the reaction.** The application would at activation time sample P from the public
   reaction table, kill both reactants and push products (`G4Molecule::BuildTrack` +
   `G4ITTrackHolder::Push`, as `examples/dose-rate-study/src/SourceInjector.cc:216-228` already
   does). Hazards from the files: killing tracks outside the stepper has made IRT_syn pair with
   killed tracks and loop forever in `FindReaction` (issue 5, `geant4-issues.md:156-163`, in the
   meso hand-over context); `CheckAndRecordResults` ignores non-alive partners
   (`G4DNAIndependentReactionTimeStepper.cc:199-201`) and `Prepare` rebuilds the reaction set on each
   interaction step (lines 60-69), which suggests but does not prove safety. Products would bypass
   `UserReactionAction` (application must log them, as for issue 9). Product placement and type-1
   (partially diffusion-controlled) semantics would have to copy `G4DNAMakeReaction`.
3. **When to do it.** Injection is pre-run into delayed lists; there is no public hook "tracks of
   this delayed list just became active" before the stepper's `CalculateStep`. Stopping and
   restarting the scheduler at each activation would reset the start time and re-trial every
   old-old contact (the double-trial mechanism), and the patch README lists "pending clocks across
   scheduler stop boundaries" as unsolved even with the patch
   (`patches/geant4/11.4.3/timed-injection/README.md`).
4. **Pre-reacting at injection** (resolve contacts before pushing, against the molecules expected
   alive at activation) is impossible in general: positions of old molecules at a future time are
   only known once the IRT has advanced there.

Verdict: a user-time-step-action emulation (detect new-old contacts with an own search when the
global time reaches an activation, trial them with the table's P, kill/produce through public API)
looks possible but unproven, with the dangling-pair hang of issue 5 as the main risk. The cheapest
fallback, already validated, is ADR 0010's: measure contacts per history and fail or flag runs
above a threshold. The first-packet double trial needs the Probability gate (or the O3 sentinel)
regardless of patch 2.

## 3. Other Geant4 11.4.3 issues on a pristine kernel

From `docs/dose-rate-pulse-study/geant4-issues.md` unless noted.

| Issue | Trigger | Symptom | Workaround | Status |
|---|---|---|---|---|
| First-packet double trial (issue 2, second half) | molecules present at scheduler start time, already trialled at capture | 4.80 +- 0.27 extra reactions per first packet (10 keV) | Probability gate or O3 sentinel (ADR 0010); not present in `examples/dose-rate-study` (no gate in `src/`; first source activates at 1 ps = start, README:110-113) | OPEN on pristine and with patch 2 |
| Patch 1: octree finder, coincident molecules (issue 1) | >= 3 molecules of **one species** at one exact point (one octree per species) | memory blow-up while building the tree; also distance-zero partners dropped, zero-radius query stack overflow, `G4DNAMakeReaction003` abort on zero distance | none needed with the 4 built-in Chemistries (audit script `coincidence_audit.py`); re-apply if a Chemistry has a 3-same-species channel | unreachable here; coincident-pair half not measured (`patch-necessity.md:80-143`) |
| Patch 3: rebound fold (issue 3) | a step overshooting a reflecting wall by more than the box length (`G4ChemReboundTransportation.cc:322-355`) | molecule silently left outside the box | own fold (`ReflectIntoInterval`, removed in revert, in git `e925b0d`); keep box >> diffusion length (box guard ratio < 3 warns, ADR 0010) | not reached at 0.1 Gy/s or 10^4 Gy/s in 4 um box; `dose-rate-study` relies on the kernel fold (`geant4-issues.md:131-136`) |
| Molecule-counter crash (issue 8) | chemistry time above ~8.6 s with a 1 fs comparer precision | `TIME_DONT_MATCH` (`G4VUserMoleculeCounter.hh:192`,...) / `RETURN_TO_THE_FUTUR` (`:486`); 2 of 7 0.1 Gy/s 1 Gy histories aborted (8.79, 9.78 s) | untested candidates: precision >= 1 ps (project uses 1 fs, `examples/dose-rate-study/include/TimeGrid.hh:32`), relative tolerance (the kernel comparer has a `VariablePrecision` mode, `G4MoleculeCounterTimeComparer.cc:63-66`), later time origin | OPEN, hypothesis (ulp at 2^33 ns = 1.9 fs) not reproduced |
| Non-reproducible chemistry (issue 15) | rebuilt binary, same config and seeds | different realisation (56750 vs 56866 IRT steps); also nested-prefix check: only 29 of 665 shorter runs match the long run to beam-off (`dose-rate-stops-1us.md:97-100`) | compare statistically, never run by run | OPEN, cause not traced |
| Delayed list at the end time (README) | a delayed list due exactly at `endTime` | never processed | end the chemistry 1 ps after the last activation (`examples/dose-rate-study/README.md:114-116`) | WORKAROUND |
| No start-time setter (issue 11) | wish to start the scheduler before the first packet | impossible (`G4Scheduler.cc:321`) | sentinel or gate | NOTE |
| Bulk-count rounding | small bulk reservoir volume | bulk count floored to `floor(N_A c V)`; (4 um)^3 at pH 7 gives 3 H3O+ instead of 3.85, rates 22 % low | separate 500 um bulk reservoir (`examples/dose-rate-study/README.md:21-25`); getter returns floored count despite `PerVolumeUnit` name (`docs/dose-rate/restricted-coupling-feasibility.md:63`) | WORKAROUND |
| Bulk reactions invisible (issue 9) | any `G4DNAScavengerProcess` reaction | products have parent ID 0, no `UserReactionAction` (`G4DNAScavengerProcess.cc:281-300`, `G4ITModelProcessor.cc:219-223`) | position matching in `ReactionLog::ObserveStep` (0 unknown origins in 12 runs) | WORKAROUND |
| No periodic images (issue 10) | periodic chemistry boundaries under IRT_syn | missed reactions across faces | reflecting box (ADR 0011) | WORKAROUND |
| Exe/DLL split on Windows (issue 12) | subclassing/copying kernel classes, calling finder singleton from exe | wrong finder instance | none except patching the DLL | NOTE |
| `ProcMan113` warning (issue 14) | rebound transport registration | "Set Ordering First is invoked twice" | none | not investigated |
| Meso issues 4-7, 13 | mesoscopic stage only | overflow, O2 hang, stale records, no recurring sources (NO-GO) | caps / fixes in `sim` | not relevant if the new code is IRT_syn only |

## 4. SBS instead of IRT_syn

The files say little:

- Issue 2 is in the IRT_syn stepper only (`geant4-issues.md:82-84`). Both dose-rate examples reject
  SBS (`examples/poisson-track-irt/README.md:29`; `examples/dose-rate-study` is IRT_syn only,
  `src/DrsPhysicsList.cc:59-61`), so no SBS multi-track run exists.
- Kernel reading (not measured): SBS checks overlap at every step with no start-time condition
  (`dna/models/src/G4DNASmoluchowskiReactionModel.cc:63-92`, `r^2 < R^2` returns a reaction;
  `G4DNAMoleculeEncounterStepper.cc:213`), so a new-old contact would react at the next step. The
  new-old defect should therefore not exist under SBS; this was not tested.
- Other SBS notes: IRT_syn alone gives +43 % H2O2 vs SBS with the same table (model difference,
  `geant4-issues.md:289-290`); SBS must keep every reaction type 0 (project bug once,
  `geant4-issues.md:287-288`). Issues 8, 9, 15, bulk rounding and the end-time quirk are not
  IRT_syn-specific in the files, but none was checked under SBS. SBS cost at 1 Gy multi-track scale is
  not discussed.

## Open unknowns

- No measured dose-rate or dose threshold for new-old contacts; never demonstrated in a real
  history beyond 1 event at 0.1 Gy/s. Larger doses, boxes or denser packets not run.
- The 250 keV stock-vs-p2 study has data on disk but no sync or analysis.
- The stale-`fSampledMinTimeStep` path for in-contact pairs off the start time (kernel reading) is
  untested: it might schedule such pairs at unrelated times rather than never.
- Whether an application-side contact trial is stable (issue 5 hang risk) is untried.
- The first-packet double trial is uncorrected in `examples/dose-rate-study` (inferred from its
  source; not stated in its docs).
- Issue 8 and issue 15 root causes; SBS behaviour of all of the above.
