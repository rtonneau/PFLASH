// HistoryConfig: the input of one `history` run, read from a small text file,
// and the absolute-time record grid of species.csv (Geant4-free).
//
// One shared IRT_syn chemistry history receives several precursor packets
// (captured separately by `capture`), each injected at its own arrival time.
// The config file says which packets, when, and how the history is observed.
//
// File format: one `key = value` per line; '#' at the start of a line (after
// blanks) starts a comment; blank lines are ignored. Every key at most once;
// an unknown key, a key that the selected mode does not use, an empty value or
// a malformed number is an error naming the line.
//
//   mode               deterministic | single | poisson | doseCutoff   (required)
//   libraryDir         packet library written by `capture`              (required)
//   endpointNs         end of the chemistry history, ns, > 0            (required; not doseCutoff)
//   chemistrySeed      seed of the chemistry history, 1..2147483647     (required)
//   scheduleFile       deterministic schedule (ArrivalSchedule.hh)      (deterministic, single)
//   singleSource       index of the one schedule row to inject alone    (single)
//   rateHz             mean arrival rate, 1/s, > 0                      (poisson)
//   exposureS          arrivals fall in [0, exposureS), s, > 0          (poisson)
//   sourceSeed         seed of the arrival sampler, 1..2147483647       (poisson, doseCutoff)
//   regionCenterUm     x y z of the placement box centre, um            (poisson, default 0 0 0)
//   regionHalfSizeUm   half extent, one value or x y z, um, >= 0        (poisson, default 50)
//   worldHalfSideUm    half side of the water world, um, > 0            (default 1000)
//   halfBoxUm          reflecting chemistry box half side, um; 0 = none (default 0; doseCutoff:
//                      if > 0 it must be smaller than worldHalfSideUm    required, > 0)
//   gridMinAgeNs       first record age after each arrival, ns, >= 0.01 (default 1; not doseCutoff)
//   gridPointsPerDecade record points per decade of age, 1..100         (default 5; not doseCutoff)
//   progressIntervalS  wall seconds between HISTORY_PROGRESS console    (default 0 = off)
//                      lines during the chemistry, >= 0
//   pH                 pH of the acid-base buffer, in (0, 14), or none   (default 7)
//                      (none = unbuffered: no H3Op(B), OHm(B))
//   bulkReactions      full: every bulk reaction acts at its own rate.  (default full)
//                      fast: the rare forms (below 2 % at this pH) of HO2/O2-,
//                      H2O2/HO2- and OH/O- convert, the main forms do not; the
//                      HO2/O2- dismutation gets its rate at this pH. Needs a
//                      buffer and pH 6.5 to 10
//                      legacy: as before 2026-12-19, HO2/O2-, H2O2/HO2- and OH/O-
//                      never convert with pH; only to reproduce older studies
//   chemistry          reaction network: PureWater, UhdrExample or      (default PureWater)
//                      Tonneau2025
//   o2Percent          dissolved O2 as % of air saturation at 1 atm O2, (default 0 = no O2)
//                      0..100; bulk O2 = o2Percent / 100 * 1.3 mM (kH, as
//                      the main project's /chem/env/scavenger O2 <v> %)
//
// doseCutoff only (ArrivalSchedule.hh "Dose cutoff", TimeGrid.hh, SteadyStateDetector.hh):
//   doseRateGyPerS     dose rate in the capture box, Gy/s, > 0          (required)
//   doseGy             dose at which the beam stops, Gy, > 0            (default 1)
//   firstPacket        library packet of the first arrival, >= 0        (default 0)
//   maxArrivals        arrival cap, 1..10000000 (exceeding it is fatal) (default 100000)
//   steadyStateWindow  arrivals per steady-state window; 0 = no stop    (default 50)
//   steadyStateTolerance relative window-to-window change, > 0          (default 0.05)
//   steadyStateMinMean species with both window means <= this are      (default 0)
//                      not compared, >= 0
//   ageGridPointsPerDecade age-grid points per decade, 0..100; 0 = no  (default 5)
//                      species_age.csv rows
//   ageGridArrivals    all | last: age grids of every arrival, or of    (default all)
//                      the last one only (the post-beam grid)
//   commonGridPointsPerDecade common-grid points per decade, 1..100     (default 10)
//   trackCount         the beam stops after exactly this many arrivals, (default 0 = stop
//                      1..maxArrivals; excludes doseGy                    at doseGy)
//   postBeamNs         chemistry after beam-off, ns, >= 0; > 0 needs    (default 0)
//                      steadyStateWindow = 0
// The doseCutoff history has no endpointNs: it ends at beam-off + postBeamNs,
// beam-off being just after the arrival that reaches doseGy (or the
// trackCount-th arrival), or earlier, at a steady-state stop. Its record times
// are the common log grid from 1 ps, commonGridPointsPerDecade per decade
// (TimeGrid.hh), plus beam-off, plus the age grids from 1 ps after each arrival
// (or after the last one). halfBoxUm must be the
// capture box of the library (checked by `history`): the dose is the energy
// deposited in that box divided by its water mass.
//
// Relative paths are relative to the directory of the config file. The
// chemistry seed and the source seed are separate on purpose: the same arrival
// schedule can be replayed with another chemistry seed, and vice versa.
//
// "single" injects one row of the deterministic schedule, alone, at its
// scheduled time and offset: the control history of that source. It keeps the
// record grid of the full schedule, so its species.csv lines up with the
// deterministic history built from the same file.
#pragma once

#include <cstddef>
#include <cstdint>
#include <filesystem>
#include <iosfwd>
#include <string>
#include <vector>

#include "ArrivalSchedule.hh"
#include "SteadyStateDetector.hh"

namespace drs
{

enum class HistoryMode { Deterministic, Single, Poisson, DoseCutoff };

const char* HistoryModeName(HistoryMode mode);

inline constexpr std::uint64_t kMaxHistorySeed = 2147483647;  // G4Random::setTheSeed takes a 32-bit long on Windows

struct DoseCutoffConfig
{
  double doseRateGyPerS = 0;
  double doseGy = 1;
  std::uint64_t sourceSeed = 0;
  std::size_t firstPacket = 0;
  std::size_t maxArrivals = 100000;
  std::size_t steadyStateWindow = 50;  // 0 = no steady-state stop
  SteadyStateSettings steadyState;      // window = steadyStateWindow when it is > 0
  int ageGridPointsPerDecade = 5;       // 0 = no age grid
  bool snapshots = false;               // write snapshots.h5 (particle positions at the snapshot times)
  int snapshotsPerDecade = 3;           // frames per decade, a subset of the common grid
  bool ageGridLastOnly = false;         // ageGridArrivals = last: only the last arrival's age grid
  int commonGridPointsPerDecade = 10;   // kCommonGridPointsPerDecade by default
  std::size_t trackCount = 0;           // > 0: stop after this many arrivals instead of at doseGy
  double postBeamNs = 0;                // chemistry after beam-off
};

inline constexpr double kO2HenryMolarPerAtm = 0.0013;  // M at 100 % O2 (main project, DnaChemistryWorld)

struct MediumConfig
{
  std::string chemistry = "PureWater";  // reaction network
  bool acidBaseBuffer = true;  // false: pH = none
  bool legacyBulk = false;     // bulkReactions = legacy
  bool fastBulk = false;       // bulkReactions = fast
  double partnerSearchUs = 1;  // partner search repeated at least this often; 0 = never (always 0 with legacy)
  double pH = 7.0;
  double o2Percent = 0;
  double O2Molar() const { return o2Percent / 100.0 * kO2HenryMolarPerAtm; }
};

struct HistoryConfig
{
  HistoryMode mode = HistoryMode::Deterministic;
  std::filesystem::path libraryDir;
  std::filesystem::path scheduleFile;  // deterministic and single only
  std::size_t singleSource = 0;        // single only
  double endpointNs = 0;               // doseCutoff: 0 here, beam-off is set by `history`
  std::uint64_t chemistrySeed = 0;
  PoissonParameters poisson;           // poisson only (rate, exposure, region, sourceSeed)
  double worldHalfSideNm = 1.0e6;
  double halfBoxNm = 0;                // 0 = unbounded
  double gridMinAgeNs = 1;
  int gridPointsPerDecade = 5;
  double progressIntervalS = 0;        // 0 = no progress lines
  DoseCutoffConfig dose;               // doseCutoff only
  MediumConfig medium;                 // every mode
};

// Throws std::runtime_error ("line N: ...") on any violation. Relative paths
// are resolved against baseDirectory.
HistoryConfig ReadHistoryConfig(std::istream& in, const std::filesystem::path& baseDirectory);

// Opens and reads a config file; relative paths are resolved against its directory.
HistoryConfig ReadHistoryConfigFile(const std::filesystem::path& file);

// Record grid guard: no record time is closer than this to an arrival time, so
// a grid point never lands on the step where a new source is counted (the
// source is counted at its activation, and the molecule counter merges times
// within kCounterPrecisionNs = 1 fs, TimeGrid.hh). Not used in doseCutoff mode,
// whose record times include the arrivals' own grids.
inline constexpr double kGridGuardNs = 5.0e-3;
inline constexpr std::size_t kMaxGridPoints = 1'000'000;

// Absolute record times, ns, increasing: for each anchor a in {0} and the
// arrival times, a + minAgeNs * 10^(k / pointsPerDecade) for k = 0, 1, ...
// while below endpointNs; points within kGridGuardNs of an arrival time are
// dropped; the endpoint is always the last point. Throws on invalid arguments
// or more than kMaxGridPoints points.
std::vector<double> BuildRecordGrid(const std::vector<double>& arrivalTimesNs, double endpointNs,
                                    double minAgeNs, int pointsPerDecade);

}  // namespace drs
