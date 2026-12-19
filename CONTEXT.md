# PFLASH

Minimal Geant4-DNA water-radiolysis chemistry. This glossary tracks the chemistry
vocabulary used in `DnaChemistryList`/`DnaChemistryWorld` and related design
discussions; it is not a spec or implementation log.

## Language

**Chemistry**:
A named, selectable definition of the reaction network (including its bulk
reactions: acid-base buffer and scavenger rates), chosen once per process before initialization. Names are PascalCase
and matched case-insensitively (`PureWater`, `BoscoloChem`, `Tonneau2025`, ...). All Chemistries
share the same dissociation channels and a common base molecule set; a Chemistry may
add **Extra molecules** of its own. `PureWater` is the default.
A Chemistry reproduces the network of a given paper or library; it is a variant of
the reaction content only, not of the time-step model, physics, or scoring.
_Avoid_: "chemistry model" (collides with the **Particle-based stage** /
**Mesoscopic stage** models, e.g. IRT_syn);
"chemistry list" (that is the Geant4 class `G4VUserChemistryList`, the driver).

**Pure-water chemistry** (the `PureWater` Chemistry, baseline chemistry):
The default Chemistry's reaction network: the diffusion-controlled radical reactions
between tracked molecules (e_aq, H, °OH, H2, H2O2, O2, O2⁻, HO2°, HO2⁻, O⁻, O3⁻...),
plus the pH-dependent acid-base buffer equilibria against the bulk `H3Op(B)`/`OHm(B)`
species. Active regardless of whether dissolved O2 is present — the network can
produce O2 purely from water radiolysis (e.g. H2O2 + °OH → HO2° → [pH equilibrium]
→ O2⁻, then O2⁻ + °OH → O2).
_Avoid_: "water chemistry" alone (ambiguous with the O2-scavenger addition below).

**Extra molecule**:
A molecule that exists only while a given **Chemistry** is selected, because its
reaction network needs a species the common base set lacks (e.g. HO3 under
`Tonneau2025`). It is a tracked molecule like any other (diffusion, species and
mesoscopic output) and is absent from every other Chemistry's output.
_Avoid_: "custom species" and "scavenger" (a **Scavenger** is a bulk background, not a
tracked molecule).

**Tonneau2025** (Chemistry):
The Chemistry reproducing the 73-reaction homogeneous pure-water network of Table 2 of
Tonneau et al., Phys. Med. Biol. 70 (2025) 235021, including its acid-base block and
the dissolved-O2 reactions. The paper solves that network as a homogeneous ODE from
100 ns; here the same reactions act on tracked molecules from the pre-chemical stage,
so the network is exercised at the earlier times the paper does not reach.
_Avoid_: "homogeneous chemistry" for the Chemistry itself (that is the paper's phase,
not a selectable name).

**UhdrExample** (Chemistry):
The water and O2 reactions of the Geant4 11.4.3 example `medical/dna/UHDR`, with that
example's rate constants and without its CO2, HCO3-, nitrogen and methanol reactions.
_Avoid_: "PureWater" for the example's constants (it differs in 7 of 9 primary reactions).

**Scavenger**:
An *exogenous* dissolved species present in the sample as a bulk component (e.g.
atmospheric O2, set via `/chem/env/scavenger O2 21 %`), acting as an additional
reactant/sink for tracked molecules. Its concentration is part of the environment
(shared by all Chemistries); the reactions it takes part in, and their rates, are
**Bulk reactions** of the selected Chemistry. A concentration of 0 means the
scavenger is absent. Consumed as it reacts, in both the **Particle-based stage** and
the **Mesoscopic stage**; restored to its initial concentration at the start of each
event's chemistry (the pool belongs to one event, never shared across events). Not
required for pure-water chemistry to
function or to produce O2 — see [[0001-baseline-acid-base-buffer]].
_Avoid_: using "scavenger" for the pH acid-base buffer network itself — that is
baseline pure-water chemistry, not a scavenger.

**Bulk species** (bulk component):
A homogeneous background concentration rather than an individually tracked,
diffusing molecule: the pH-owned pseudo-species (name suffix `(B)`, e.g. `H3Op(B)`,
`OHm(B)`), bulk water, and any **Scavenger** (which, unlike the pH pool, is keyed on
the ordinary species name, e.g. `O2` — the same species can exist both as tracked
radiolytic molecules and as a bulk background). Reactions against a bulk species
only fire as **Bulk reactions**. A bulk species is never an individual molecule and
never appears in the species output.

**Bulk reaction**:
A reaction of a tracked molecule with a bulk species, defined per molecule by the
selected Chemistry: the acid-base buffer equilibria (against `H3Op(B)`/`OHm(B)`/
water) and the scavenger reactions (e.g. e_aq + O2(bulk) → O2⁻). Distinct from the
bimolecular reactions between two tracked molecules. A Chemistry defines each bulk
reaction once; it applies in both stages of the chemistry. Bulk reactions are not
counted in the reaction output.
_Avoid_: "acid-base reaction" as the umbrella term — acid-base is only one kind of
bulk reaction.

**Chemistry mode**:
How an event's chemistry is run, chosen in the macro before initialisation: **SBS**
(step-by-step, particle-based all the way to the end time), **IRT_syn** (particle-based
only, no hand-over) or **IRT_syn + mesoscopic** (particle-based stage, then the
**Mesoscopic stage**; the default). The mesoscopic stage is only available after
IRT_syn. Independent of the **Chemistry** (reaction content) and of the **Scavenger**,
except that SBS treats every reaction as fully diffusion-controlled while IRT_syn
treats the catalogue's Type II/IV pairs as partially diffusion-controlled.
_Avoid_: "model" alone (also names physics models), "time-step model" in user-facing text.

**Particle-based stage**:
The first part of an event's chemistry, from the end of the pre-chemical stage to
the **Hand-over time**: every radiolytic molecule is an individual particle with a
position, and reactions between two of them are sampled from their separation
(independent reaction times, synchronous variant: IRT_syn). Species and reaction
counts of this stage are the species output and the reaction output.
_Avoid_: "microscopic stage" (fine informally, but use one name); "IRT" alone (the
classic, non-synchronous IRT is not used). Under the SBS **Chemistry mode** the
whole chemistry is a single particle-based stage.

**Mesoscopic stage**:
The second part of an event's chemistry, from the **Hand-over time** to the end
time: molecules are no longer individuals but counts per small cubic cell of the
water box, reacting within a cell and hopping between neighbouring cells
(compartment-based reaction-diffusion). It reaches long times (up to seconds) that
the particle-based stage cannot afford. Its species counts are a separate output;
which reaction fired is not recorded.
_Avoid_: "voxel geometry" or "voxelization" for its cells — the geometry stays one
homogeneous water box; the cells exist only inside the chemistry.

**Spatial snapshot**:
The state of one event's **Mesoscopic stage** mesh at one record time: every cell
holding at least one molecule, with its centre, its side (which grows as the mesh
coarsens) and its molecule count per tracked species. Opt-in output, one per
record time of the mesoscopic log grid.
_Avoid_: "voxel dump", "concentration map" (counts are stored; concentration is
derived from count and cell side).

**Hand-over time**:
The moment of an event's chemistry at which the **Particle-based stage** stops and
the **Mesoscopic stage** takes over, carrying every remaining molecule into the
cells. Configurable; a few nanoseconds by default.

**Dump**:
One flush of everything accumulated since the previous flush (or program start) into
output files, then a reset — issued by `/run/dumpDataAndReset` or
`/run/dumpDataAndResetToDir`, or by the automatic exit-time flush. A dump is the unit
of "one simulation" for output purposes: it may cover several `/run/beamOn` calls.
_Avoid_: "run" or "simulation" for this unit — a Geant4 run is a single `/run/beamOn`.

**Manifest**:
The structured description of one **Dump**, written next to the data files it
describes: what was simulated (beam per run, Chemistry, environment), how (seed,
threads), the totals (events, energy deposit) and which files the dump produced.
Every dump has exactly one.
_Avoid_: "metadata" (the `Reactions` product's reaction-id → label table is the
**reaction catalogue**).

**Output product**:
One kind of data a **Dump** writes, with one table schema (columns, units) shared by
every **Output format** it is written in: `Species`, `SpeciesMeso`, `Reactions`,
`PhysicsInteractions`, `TrackLengths`, `PreChemical`, `SpeciesMesoSpatial`. Each has
its own format command (`/output/<product>/format`). The **Manifest** is not an
output product: it is always JSON.
_Avoid_: "data type", "output file" (one product can be several files).

**Output format**:
The encoding an **Output product** is written in: `txt`, `csv`, `h5` or `root`, or
`none` (not written). A product can be written in several formats at once; a
product does not accept every format (`SpeciesMesoSpatial`: `h5`/`root` only).

**Default format**:
The format list (`/output/defaultFormat`) used by every **Output product** that has
no format command of its own, minus the formats that product does not accept.
`SpeciesMesoSpatial` never follows it. Built-in value: `csv`.

**Pre-chemical file**:
The per-event record of what the physical stage handed to the chemical stage: every
ionised or excited water molecule and every solvated electron, with energy and
position (the `PreChemical` **Output product**). In `txt`/`csv`, one file per event,
including an empty one when the event made none; in `h5`/`root`, one file per
**Dump** holding every event. It belongs to the **Dump** that covers its run and is
listed in that dump's **Manifest**.
_Avoid_: "output_event file", "chemistry output" (the chemical stage's own results are
the species and reaction files).

**Primary track**:
The path of the one particle the gun fires per event (track 1), through the physical
stage only: its length, its kinetic energy at start and end, and how it ended
(stopped in the water, escaped the box, or killed by the primary killer).
_Avoid_: "primary particle" for the length (the particle is the thing, the track is its path).

**Secondary electron**:
Any electron of an event other than the primary, whatever its generation (the whole
delta-ray tree). A **First-generation secondary electron** is one whose parent is
the primary itself. Their summed track lengths and counts are recorded per event.
_Avoid_: "delta electron" (usually implies an energy threshold), "daughter" alone
(ambiguous between first generation and all generations).

**Chemical checkpoint** (planned):
Saved unfinished chemistry for every event in a run at a common configured
**Checkpoint time**, including the state needed for exact continuation in the
checkpoint-capable mode. Staged and uninterrupted executions of that mode must
follow the same per-event random streams on the same build and machine, with the
same worker count. This capability is under design, not implemented.
_Avoid_: "dump" (an existing **Dump** publishes accumulated results and resets them;
it does not preserve resumable chemistry).

**Checkpoint time** (planned):
The exact elapsed chemistry time, greater than 1 ps, represented by every event
in a **Chemical checkpoint**. Reactions scheduled later remain pending; rounding
up to the next completed chemistry step is not permitted.

**Build mode** (poisson-track-irt):
Whether the example is built against stock Geant4 11.4.3 (`stock`, the default)
or a Geant4 with the local timed-injection patches (`patched`). It is part of the
packet compatibility tag, so each mode refuses the other's libraries.
_Reverted 2026-11-14_: the example has only the patched mode again (ADR 0010, status note).

**Startup contacts**:
The contact trials IRT_syn runs, as zero-time steps at the chemistry start time,
for molecule pairs already within their effective reaction radius. In the stock
**Build mode** a packet is captured after them.
_Avoid_: "first step" (the first positive step comes after them).

**New-old contact**:
A molecule from a newly activated packet lying within the effective reaction
radius of a molecule already in the history. The stock kernel never trials it,
so its count measures missed reactions; it is a diagnostic, not a correction.

**Track packet** (planned feasibility study):
A reusable initial chemical-species cloud from one primary electron, retaining
its species/configuration state, correlated positions, chemical age and energy
deposited in a specified geometry. Sampling a packet keeps its cloud and deposited
energy together. It is an initial condition, not a live chemical checkpoint.

**Irradiation history** (planned feasibility study):
One shared chemical system receiving multiple track packets at scheduled times,
so species from different packets can react. Independent histories provide
statistical replicas; distributing their interacting packets among independent
chemistry workers would change the model.

**Dose cutoff** (dose-rate study):
The target total dose of one irradiation history (1 Gy in the dose-rate study).
Tracks arrive (the first at t = 0, the rest Poisson at the rate set by the mean
dose rate) until the deposited dose reaches it; that arrival is **Beam-off**. The
chemistry ends at Beam-off, or after the **Post-beam window** when one is set. The
delivered dose overshoots by at most one track.
_Avoid_: "dose cap" (suggests discarding tracks), "exposure duration" (that fixes
the time window instead).

**Beam stop** (dose-rate study):
Ending the beam after exactly k tracks instead of at a target dose; the dose at the
stop is whatever those k tracks deposited.
_Avoid_: "dose cutoff" (that stops at a dose, not at a track count).

**Post-beam window** (dose-rate study):
The chemistry after **Beam-off** with no new tracks (1 us in the beam-stop study);
it shows how the system relaxes once irradiation ends.
_Avoid_: "pause" (no beam resumes after it).

**Stop series** (dose-rate study):
The runs of one dose rate and one realization that stop after increasing track
counts. They share the same tracks in the same order, so each is a snapshot of one
history at a different stop, each followed by its own **Post-beam window**; the
windows are not chained.

**Active energy** (dose-rate study):
The energy deposited by the tracks activated in the last 1 us before **Beam-off**:
the tracks whose spurs are still evolving in the **Post-beam window**. At low dose
rates it is the last track alone. Post-beam changes are normalised by it rather than
by the total dose, which would dilute one fresh track among all earlier ones.

**Steady-state stop** (dose-rate study):
Ending a history before **Beam-off** once every species' mean count over the last
window of arrivals matches the previous window within a configured tolerance; G(t)
beyond is extrapolated as steady-state count over cumulative energy and flagged.
_Avoid_: "equilibrium" (the system is driven, not at equilibrium).

**Particle snapshot** (dose-rate study):
The positions and species of every live tracked molecule of a particle-based history
at one record time, written opt-in for 3D movies. Distinct from the mesoscopic
**Spatial snapshot**, which stores counts per cell.

**Kernel variant** (patch-necessity suite):
A private Geant4 11.4.3 install built from the pristine source plus a named set of
the local dose-rate patches: `stock` (none, the shared install), `p<N>` (patch N
alone), `all` (patches 1, 2 and the rebound fold 3), `all-<N>` (all except N).
_Avoid_: "patched Geant4" without naming the variant.

**Sufficiency check** / **Necessity check** (patch-necessity suite):
A sufficiency check runs a minimal kernel fixture on `stock` (defect observed) and
`p<N>` (defect gone): patch N alone fixes its issue. A necessity check runs a short
dose-rate-study history on `all` and `all-<N>`: without patch N the dose-rate
application shows the defect.

**Study** (study tooling, global `/g4-study` skill):
One scientific question answered by simulation (e.g. "G(t) vs dose rate, pulse
resolved"), with an id `YYYY-MM-DD__<slug>`, an aim, a status (planned, running,
done, abandoned), its **Study runs** grouped in **Run sets**, and links to the gps
session and the report in the repo. Its data live under the **Studies root**,
never in git.
_Avoid_: "session" (that is a gps session, which may host or span studies),
"experiment", "campaign".

**Run set** (study tooling):
A named group of **Study runs** of one Study that share a configuration and differ
by seed or swept parameter (e.g. `plan_pulse`, `plan_pulse_lo`).
_Avoid_: "batch" (the g4run queue term), "plan" (collides with gps plans).

**Study run** (study tooling):
One process execution (e.g. `sim.exe`, `history.exe`) launched through the study
wrapper, in its own run directory with its **Provenance stamp**, inputs, output
and log. Smoke and unit-test runs are not Study runs.

**Provenance stamp** (study tooling):
The machine-written record of what a Study run was: command line, macro/config
text, seeds, git commit, branch, dirty flag and diff, executable and DLL hashes
(plus a snapshot), the Geant4 install used with its version and patch set,
machine and hardware, start and end time, exit code, wall time, peak memory.
_Avoid_: "manifest" (that is the simulation's own `Manifest.json` per **Dump**).

**Studies root** (study tooling):
The machine-local directory named by the `STUDIES_ROOT` user environment variable
that holds every Study's data, per project. Paths under it are written as
`${STUDIES_ROOT}/...` wherever they are recorded.

**Study index** (study tooling):
The committed list of a project's Studies (one line each: id, question, status,
machine, `${STUDIES_ROOT}` path, report link). The only trace of study data in git.

**Exposure duration** (planned feasibility study):
The fixed primary-arrival window length, equal to nominal dose divided by requested
mean dose rate. Poisson arrivals make each history's actual deposited dose fluctuate;
actual dose is measured from deposited energy rather than forced to the nominal dose.

**Phase-space file** (phase-space-source):
The stage-1 output of `examples/phase-space-source`: a binary `.phsp` file of fixed-size
records plus a `.json` header (format version, unique file ID, digest, beam, depth, box,
lattice pitch, physics, seed, number of primaries fired, number of histories written).
One record is one **Inward crossing**. Read once per stage-2 run; any number of runs may
read it.
_Avoid_: "track packet" (that is a species cloud at 1 ps, not particles).

**Phase-space history** (phase-space-source):
All records of one stage-1 primary in one scoring box (lattice box index ix, iy),
identified by (file ID, history index), the index counting written histories 0..N-1 in
file order (sorted by stage-1 event ID, then box). A primary entering several lattice
boxes gives several histories. Primaries with no crossing are not written but are
counted in the header. One phase-space history is one stage-2 event.
_Avoid_: "track" for the group (a history holds many tracks).

**Inward crossing** (phase-space-source):
A step of any track that starts outside a scoring box and ends inside it in stage 1. The
same track can cross inward several times; each crossing is one record (ADR 0014).

**Scoring lattice** (phase-space-source):
Identical scoring boxes on a lateral square lattice of pitch P at the scoring depth,
used to represent a broad uniform beam; each record is shifted into its own box's frame.
Pitch 0 means a single box on the axis.
