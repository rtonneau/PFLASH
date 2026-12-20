#include "HistoryConfig.hh"

#include <cmath>
#include <cstdio>
#include <sstream>

#include "TestCheck.hh"

using namespace drs;

namespace
{

HistoryConfig Read(const std::string& text)
{
  std::istringstream in(text);
  return ReadHistoryConfig(in, "base");
}

const std::string kDeterministic =
    "# a comment\n"
    "mode = deterministic\n"
    "\n"
    "libraryDir = lib\n"
    "  scheduleFile=schedule.txt  \n"
    "endpointNs = 3e6\n"
    "chemistrySeed = 7\n";

const std::string kPoisson =
    "mode = poisson\n"
    "libraryDir = /abs/lib\n"
    "endpointNs = 3e6\n"
    "chemistrySeed = 2147483647\n"
    "rateHz = 2000\n"
    "exposureS = 2e-3\n"
    "sourceSeed = 11\n";

void TestDeterministic()
{
  const auto config = Read(kDeterministic);
  CHECK(config.mode == HistoryMode::Deterministic);
  CHECK(config.libraryDir == std::filesystem::path("base/lib").lexically_normal());
  CHECK(config.scheduleFile == std::filesystem::path("base/schedule.txt").lexically_normal());
  CHECK(config.endpointNs == 3e6);
  CHECK(config.chemistrySeed == 7);
  // Defaults.
  CHECK(config.worldHalfSideNm == 1.0e6);
  CHECK(config.halfBoxNm == 0);
  CHECK(config.gridMinAgeNs == 1);
  CHECK(config.gridPointsPerDecade == 5);
  CHECK(config.progressIntervalS == 0);
  CHECK(std::string(HistoryModeName(config.mode)) == "deterministic");

  const auto boxed = Read(kDeterministic + "worldHalfSideUm = 3\nhalfBoxUm = 1.5\ngridMinAgeNs = 0.1\n"
                                           "gridPointsPerDecade = 10\nprogressIntervalS = 30\n");
  CHECK(boxed.progressIntervalS == 30);
  CHECK(boxed.worldHalfSideNm == 3000);
  CHECK(boxed.halfBoxNm == 1500);
  CHECK(boxed.gridMinAgeNs == 0.1);
  CHECK(boxed.gridPointsPerDecade == 10);

  const auto single = Read("mode = single\nlibraryDir = lib\nscheduleFile = s.txt\nendpointNs = 10\n"
                           "chemistrySeed = 1\nsingleSource = 2\n");
  CHECK(single.mode == HistoryMode::Single);
  CHECK(single.singleSource == 2);
}

void TestPoisson()
{
  const auto config = Read(kPoisson);
  CHECK(config.mode == HistoryMode::Poisson);
  CHECK(config.libraryDir == std::filesystem::path("/abs/lib").lexically_normal());
  CHECK(config.chemistrySeed == 2147483647);
  CHECK(config.poisson.rateHz == 2000);
  CHECK(config.poisson.exposureS == 2e-3);
  CHECK(config.poisson.sourceSeed == 11);
  CHECK(config.poisson.regionCenterNm[0] == 0 && config.poisson.regionCenterNm[2] == 0);
  CHECK(config.poisson.regionHalfSizeNm[1] == 50000);

  const auto region = Read(kPoisson + "regionCenterUm = 1 -2 3\nregionHalfSizeUm = 20\n");
  CHECK(region.poisson.regionCenterNm[0] == 1000 && region.poisson.regionCenterNm[1] == -2000 &&
        region.poisson.regionCenterNm[2] == 3000);
  CHECK(region.poisson.regionHalfSizeNm[0] == 20000 && region.poisson.regionHalfSizeNm[2] == 20000);
  const auto anisotropic = Read(kPoisson + "regionHalfSizeUm = 1 0 3\n");
  CHECK(anisotropic.poisson.regionHalfSizeNm[1] == 0 && anisotropic.poisson.regionHalfSizeNm[2] == 3000);
}

const std::string kDose =
    "mode = doseCutoff\n"
    "libraryDir = lib\n"
    "halfBoxUm = 2\n"
    "worldHalfSideUm = 3\n"
    "chemistrySeed = 5\n"
    "doseRateGyPerS = 1e4\n"
    "sourceSeed = 9\n";

void TestDoseCutoff()
{
  const auto config = Read(kDose);
  CHECK(config.mode == HistoryMode::DoseCutoff);
  CHECK(std::string(HistoryModeName(config.mode)) == "doseCutoff");
  CHECK(config.halfBoxNm == 2000);
  CHECK(config.dose.doseRateGyPerS == 1e4);
  CHECK(config.dose.sourceSeed == 9);
  // Defaults: 1 Gy, the steady-state stop on with W = 50 and 5 %.
  CHECK(config.dose.doseGy == 1);
  CHECK(config.dose.firstPacket == 0);
  CHECK(config.dose.maxArrivals == 100000);
  CHECK(config.dose.steadyStateWindow == 50);
  CHECK(config.dose.steadyState.window == 50);
  CHECK(config.dose.steadyState.tolerance == 0.05);
  CHECK(config.dose.steadyState.minMean == 0);
  CHECK(config.dose.ageGridPointsPerDecade == 5);

  const auto custom = Read(kDose + "doseGy = 0.5\nfirstPacket = 100\nmaxArrivals = 2000\n"
                                   "steadyStateWindow = 20\nsteadyStateTolerance = 0.02\n"
                                   "steadyStateMinMean = 3\nageGridPointsPerDecade = 0\n");
  CHECK(custom.dose.doseGy == 0.5);
  CHECK(custom.dose.firstPacket == 100);
  CHECK(custom.dose.maxArrivals == 2000);
  CHECK(custom.dose.steadyStateWindow == 20 && custom.dose.steadyState.window == 20);
  CHECK(custom.dose.steadyState.tolerance == 0.02);
  CHECK(custom.dose.steadyState.minMean == 3);
  CHECK(custom.dose.ageGridPointsPerDecade == 0);
  // Window 0 switches the stop off; the detector settings stay valid.
  const auto off = Read(kDose + "steadyStateWindow = 0\n");
  CHECK(off.dose.steadyStateWindow == 0 && off.dose.steadyState.window == 1);

  // Snapshots: off by default; 3 per decade when on.
  CHECK(!config.dose.snapshots && config.dose.snapshotsPerDecade == 3);
  const auto snaps = Read(kDose + "snapshots = true\n");
  CHECK(snaps.dose.snapshots && snaps.dose.snapshotsPerDecade == 3);
  const auto dense = Read(kDose + "snapshots = on\nsnapshotsPerDecade = 10\n");
  CHECK(dense.dose.snapshots && dense.dose.snapshotsPerDecade == 10);
  CHECK(!Read(kDose + "snapshots = false\n").dose.snapshots);
  CHECK_THROWS(Read(kDose + "snapshots = yes\n"), "not true or false");
  CHECK_THROWS(Read(kDose + "snapshots = true\nsnapshotsPerDecade = 0\n"), "outside");
  CHECK_THROWS(Read(kDose + "snapshots = true\nsnapshotsPerDecade = 11\n"), "outside");
  CHECK_THROWS(Read(kDose + "snapshotsPerDecade = 3\n"), "needs snapshots = true");
  CHECK_THROWS(Read(kPoisson + "snapshots = true\n"), "not used by mode poisson");

  // The end is beam-off: no endpoint, no timed grid keys; the box is required.
  CHECK_THROWS(Read(kDose + "endpointNs = 100\n"), "not used by mode doseCutoff");
  CHECK_THROWS(Read(kDose + "gridPointsPerDecade = 5\n"), "not used by mode doseCutoff");
  CHECK_THROWS(Read(kDose + "rateHz = 5\n"), "not used by mode doseCutoff");
  CHECK_THROWS(Read(kPoisson + "doseGy = 1\n"), "not used by mode poisson");
  CHECK_THROWS(Read("mode = doseCutoff\nlibraryDir = lib\nchemistrySeed = 5\ndoseRateGyPerS = 1e4\n"
                    "sourceSeed = 9\n"),
               "needs halfBoxUm > 0");
  CHECK_THROWS(Read("mode = doseCutoff\nlibraryDir = lib\nhalfBoxUm = 2\nworldHalfSideUm = 3\n"
                    "chemistrySeed = 5\nsourceSeed = 9\n"),
               "missing required key 'doseRateGyPerS'");
  CHECK_THROWS(Read("mode = doseCutoff\nlibraryDir = lib\nhalfBoxUm = 2\nworldHalfSideUm = 3\n"
                    "chemistrySeed = 5\ndoseRateGyPerS = 1e4\n"),
               "missing required key 'sourceSeed'");
  CHECK_THROWS(Read(kDose + "doseGy = 0\n"), "must be positive");
  CHECK_THROWS(Read(kDose + "doseGy = -1\n"), "must be positive");
  CHECK_THROWS(Read(kDose + "maxArrivals = 0\n"), "is outside");
  CHECK_THROWS(Read(kDose + "steadyStateTolerance = 0\n"), "must be positive");
  CHECK_THROWS(Read(kDose + "steadyStateMinMean = -1\n"), "must not be negative");
  CHECK_THROWS(Read(kDose + "ageGridPointsPerDecade = 101\n"), "is outside");
  CHECK_THROWS(Read(kDose + "steadyStateWindow = 1.5\n"), "steadyStateWindow");
}

void TestDoseStopsAndPostBeam()
{
  // Defaults: stop at doseGy, no post-beam chemistry, every age grid, 10 per decade.
  const auto config = Read(kDose);
  CHECK(config.dose.trackCount == 0 && config.dose.postBeamNs == 0);
  CHECK(!config.dose.ageGridLastOnly && config.dose.commonGridPointsPerDecade == 10);

  const auto stops = Read(kDose + "trackCount = 28\npostBeamNs = 1000\nsteadyStateWindow = 0\n"
                                  "ageGridArrivals = last\ncommonGridPointsPerDecade = 20\n");
  CHECK(stops.dose.trackCount == 28 && stops.dose.postBeamNs == 1000);
  CHECK(stops.dose.ageGridLastOnly && stops.dose.commonGridPointsPerDecade == 20);
  CHECK(!Read(kDose + "ageGridArrivals = all\n").dose.ageGridLastOnly);
  // postBeamNs = 0 is today's behaviour and keeps the steady-state stop allowed.
  CHECK(Read(kDose + "postBeamNs = 0\n").dose.steadyStateWindow == 50);
  // More snapshots per decade are allowed when the common grid is denser.
  CHECK(Read(kDose + "commonGridPointsPerDecade = 20\nsnapshots = true\nsnapshotsPerDecade = 20\n")
            .dose.snapshotsPerDecade == 20);

  CHECK_THROWS(Read(kDose + "trackCount = 5\ndoseGy = 1\n"), "excludes doseGy");
  CHECK_THROWS(Read(kDose + "trackCount = 0\n"), "is outside");
  CHECK_THROWS(Read(kDose + "maxArrivals = 10\ntrackCount = 11\n"), "is outside");
  CHECK_THROWS(Read(kDose + "postBeamNs = 1000\n"), "needs steadyStateWindow = 0");
  CHECK_THROWS(Read(kDose + "steadyStateWindow = 0\npostBeamNs = -1\n"), "zero or positive");
  CHECK_THROWS(Read(kDose + "ageGridArrivals = first\n"), "not all or last");
  CHECK_THROWS(Read(kDose + "commonGridPointsPerDecade = 0\n"), "is outside");
  CHECK_THROWS(Read(kDose + "commonGridPointsPerDecade = 101\n"), "is outside");
  CHECK_THROWS(Read(kDose + "snapshots = true\nsnapshotsPerDecade = 11\n"), "outside");
  CHECK_THROWS(Read(kPoisson + "trackCount = 5\n"), "not used by mode poisson");
  CHECK_THROWS(Read(kPoisson + "postBeamNs = 5\n"), "not used by mode poisson");
}

void TestMedium()
{
  // Default: pH 7 buffer, no O2 (the behaviour before these keys existed).
  const auto base = Read(kDose);
  CHECK(base.medium.acidBaseBuffer && base.medium.pH == 7.0 && base.medium.o2Percent == 0);
  CHECK(base.medium.O2Molar() == 0);

  const auto unbuffered = Read(kDose + "pH = none\no2Percent = 21\n");
  CHECK(!unbuffered.medium.acidBaseBuffer);
  CHECK(std::abs(unbuffered.medium.O2Molar() - 0.21 * 0.0013) < 1e-12);
  CHECK(Read(kDose + "pH = 5.5\n").medium.pH == 5.5);
  // Every mode takes them.
  CHECK(!Read(kPoisson + "pH = none\n").medium.acidBaseBuffer);

  CHECK(base.medium.chemistry == "PureWater");
  CHECK(base.medium.partnerSearchUs == 1);
  CHECK(Read(kDose + "bulkReactions = legacy\n").medium.partnerSearchUs == 0);
  CHECK(Read(kDose + "partnerSearchUs = 5\n").medium.partnerSearchUs == 5);
  CHECK_THROWS(Read(kDose + "partnerSearchUs = -1\n"), "must be 0 (never)");
  CHECK(!base.medium.legacyBulk);
  CHECK(Read(kDose + "bulkReactions = legacy\n").medium.legacyBulk);
  CHECK(!Read(kDose + "bulkReactions = full\n").medium.legacyBulk);
  CHECK_THROWS(Read(kDose + "bulkReactions = some\n"), "must be full, fast or legacy");
  CHECK(Read(kDose + "bulkReactions = fast\n").medium.fastBulk);
  CHECK_THROWS(Read(kDose + "bulkReactions = fast\npH = 5.5\n"), "fast needs a pH");
  CHECK_THROWS(Read(kDose + "bulkReactions = fast\npH = none\n"), "fast needs a pH");
  CHECK(Read(kDose + "chemistry = UhdrExample\n").medium.chemistry == "UhdrExample");
  CHECK(Read(kDose + "chemistry = Tonneau2025\n").medium.chemistry == "Tonneau2025");
  CHECK_THROWS(Read(kDose + "chemistry = Other\n"), "must be PureWater, UhdrExample or Tonneau2025");

  CHECK_THROWS(Read(kDose + "pH = 14\n"), "must be in (0, 14) or none");
  CHECK_THROWS(Read(kDose + "pH = 0\n"), "must be in (0, 14) or none");
  CHECK_THROWS(Read(kDose + "pH = neutral\n"), "pH");
  CHECK_THROWS(Read(kDose + "o2Percent = -1\n"), "must be in [0, 100]");
  CHECK_THROWS(Read(kDose + "o2Percent = 101\n"), "must be in [0, 100]");
}

void TestRejections()
{
  // Syntax.
  CHECK_THROWS(Read(kDeterministic + "this line has no equals sign\n"), "line 8: expected 'key = value'");
  CHECK_THROWS(Read(kDeterministic + " = 3\n"), "missing key");
  CHECK_THROWS(Read(kDeterministic + "colour = blue\n"), "unknown key 'colour'");
  CHECK_THROWS(Read(kDeterministic + "endpointNs = \n"), "empty value");
  CHECK_THROWS(Read(kDeterministic + "chemistrySeed = 8\n"), "repeated (first on line 7)");
  // Mode.
  CHECK_THROWS(Read("libraryDir = lib\n"), "missing required key 'mode'");
  CHECK_THROWS(Read("mode = burst\n"), "not one of deterministic, single, poisson");
  CHECK_THROWS(Read(kDeterministic + "rateHz = 5\n"), "not used by mode deterministic");
  CHECK_THROWS(Read(kDeterministic + "singleSource = 0\n"), "not used by mode deterministic");
  CHECK_THROWS(Read(kPoisson + "scheduleFile = s.txt\n"), "not used by mode poisson");
  // Required keys.
  CHECK_THROWS(Read("mode = deterministic\nlibraryDir = lib\nendpointNs = 10\nchemistrySeed = 1\n"),
               "missing required key 'scheduleFile'");
  CHECK_THROWS(Read("mode = deterministic\nscheduleFile = s\nendpointNs = 10\nchemistrySeed = 1\n"),
               "missing required key 'libraryDir'");
  CHECK_THROWS(Read("mode = single\nlibraryDir = lib\nscheduleFile = s\nendpointNs = 10\nchemistrySeed = 1\n"),
               "missing required key 'singleSource'");
  CHECK_THROWS(Read("mode = poisson\nlibraryDir = lib\nendpointNs = 3e6\nchemistrySeed = 1\nrateHz = 1\n"
                    "exposureS = 1e-3\n"),
               "missing required key 'sourceSeed'");
  // Numbers.
  CHECK_THROWS(Read("mode = deterministic\nlibraryDir = l\nscheduleFile = s\nendpointNs = abc\nchemistrySeed = 1\n"),
               "line 4: endpointNs: 'abc' is not a finite number");
  CHECK_THROWS(Read("mode = deterministic\nlibraryDir = l\nscheduleFile = s\nendpointNs = inf\nchemistrySeed = 1\n"),
               "not a finite number");
  CHECK_THROWS(Read("mode = deterministic\nlibraryDir = l\nscheduleFile = s\nendpointNs = -1\nchemistrySeed = 1\n"),
               "must be positive");
  CHECK_THROWS(Read("mode = deterministic\nlibraryDir = l\nscheduleFile = s\nendpointNs = 1 2\nchemistrySeed = 1\n"),
               "expected one number");
  // Seeds: 1..2147483647, plain digits.
  for (const auto* seed : {"0", "-1", "+3", "2147483648", "99999999999999999999", "1.5", "7x"})
    CHECK_THROWS(Read("mode = deterministic\nlibraryDir = l\nscheduleFile = s\nendpointNs = 10\nchemistrySeed = " +
                      std::string(seed) + "\n"),
                 "chemistrySeed");
  CHECK_THROWS(Read(kDeterministic + "gridPointsPerDecade = 0\n"), "gridPointsPerDecade");
  CHECK_THROWS(Read(kDeterministic + "gridPointsPerDecade = 101\n"), "gridPointsPerDecade");
  CHECK_THROWS(Read(kDeterministic + "gridMinAgeNs = 0.001\n"), "at least 0.01 ns");
  CHECK_THROWS(Read(kDeterministic + "progressIntervalS = -1\n"), "zero (off) or positive");
  CHECK_THROWS(Read(kDeterministic + "gridMinAgeNs = 3e6\n"), "smaller than endpointNs");
  // Geometry.
  CHECK_THROWS(Read(kDeterministic + "worldHalfSideUm = 0\n"), "worldHalfSideUm: must be positive");
  CHECK_THROWS(Read(kDeterministic + "halfBoxUm = -1\n"), "zero (no box) or positive");
  CHECK_THROWS(Read(kDeterministic + "halfBoxUm = 1000\n"), "smaller than the world");
  // Poisson parameters.
  CHECK_THROWS(Read(kPoisson + "regionCenterUm = 1 2\n"), "three numbers");
  CHECK_THROWS(Read(kPoisson + "regionHalfSizeUm = 1 2\n"), "one number or three");
  CHECK_THROWS(Read(kPoisson + "regionHalfSizeUm = -1\n"), "must not be negative");
  CHECK_THROWS(Read("mode = poisson\nlibraryDir = l\nendpointNs = 2e6\nchemistrySeed = 1\nrateHz = 1\n"
                    "exposureS = 2e-3\nsourceSeed = 1\n"),
               "later than the exposure window");
  CHECK_THROWS(Read("mode = poisson\nlibraryDir = l\nendpointNs = 3e6\nchemistrySeed = 1\nrateHz = 0\n"
                    "exposureS = 2e-3\nsourceSeed = 1\n"),
               "rateHz: must be positive");
  // Missing file.
  CHECK_THROWS(ReadHistoryConfigFile("does-not-exist/none.cfg"), "cannot open");
}

void TestRecordGrid()
{
  // No arrival but the one at 0: log points from 1 ns, 1 per decade, then the endpoint.
  const auto simple = BuildRecordGrid({0.0}, 1000.0, 1.0, 1);
  CHECK(simple.size() == 4);
  CHECK(simple[0] == 1.0 && simple[1] == 10.0 && simple[2] == 100.0 && simple[3] == 1000.0);

  // A later arrival restarts the log ladder; points near it are dropped.
  const auto grid = BuildRecordGrid({0.0, 50.0}, 200.0, 1.0, 2);
  for (std::size_t i = 1; i < grid.size(); ++i) CHECK(grid[i] > grid[i - 1]);
  CHECK(grid.back() == 200.0);
  bool sawRestart = false;
  for (const double t : grid)
  {
    CHECK(std::abs(t - 50.0) >= kGridGuardNs);
    if (t == 51.0) sawRestart = true;
  }
  CHECK(sawRestart);

  // A point from the 0 anchor that falls just after an arrival is dropped:
  // 0 + 1 * 10^(2/1) = 100 ns lies on the arrival at 100.002 ns.
  const auto guarded = BuildRecordGrid({100.002}, 1000.0, 1.0, 1);
  for (const double t : guarded) CHECK(std::abs(t - 100.002) >= kGridGuardNs);
  CHECK(guarded.front() == 1.0);

  // No arrival at all (zero Poisson arrivals): the 0 anchor alone.
  CHECK(BuildRecordGrid({}, 1000.0, 1.0, 1).size() == 4);

  CHECK_THROWS(BuildRecordGrid({0.0}, 0.0, 1.0, 1), "endpoint");
  CHECK_THROWS(BuildRecordGrid({0.0}, 10.0, 0.0, 1), "minimum age");
  CHECK_THROWS(BuildRecordGrid({0.0}, 10.0, 1.0, 0), "points per decade");
  CHECK_THROWS(BuildRecordGrid({10.0}, 10.0, 1.0, 1), "arrival time");
  CHECK_THROWS(BuildRecordGrid({-1.0}, 10.0, 1.0, 1), "arrival time");
}

}  // namespace

int main()
{
  TestDeterministic();
  TestPoisson();
  TestDoseCutoff();
  TestDoseStopsAndPostBeam();
  TestMedium();
  TestRejections();
  TestRecordGrid();
  std::puts("HistoryConfigTest passed");
  return 0;
}
