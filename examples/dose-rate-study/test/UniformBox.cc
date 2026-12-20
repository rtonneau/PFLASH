// Helper of the HistoryUniform tests: molecules placed evenly in the 4 um box,
// for which the rate equations give the answer.
//   UniformBox make <library dir> <n>            n OH + n O2-
//   UniformBox check <species.csv> <n> <ms> <tolerance>   OH reacted = rate equations +- tolerance (fraction)
// Rate constants of UhdrExample (/M/s): OH + OH 5.5e9 (two OH lost), OH + O2- 1.07e10.

#include "CaptureLibrary.hh"
#include "DrsPhysicsTag.hh"
#include "PrecursorPacket.hh"

#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <random>
#include <stdexcept>
#include <string>

namespace
{

void Make(const std::filesystem::path& directory, int n)
{
  drs::PrecursorPacket packet;
  packet.compatibilityTag = drs::kPacketCompatibilityTag;
  packet.primaryParticle = "e-";
  packet.primaryEnergyEv = packet.energyDepositEv = 1000;
  packet.captureHalfSideNm = 2000;
  packet.captureTimeNs = 1e-3;
  std::mt19937_64 random(1);
  std::uniform_real_distribution<double> coordinate(-1999.9, 1999.9);
  for (int i = 0; i < 2 * n; ++i)
  {
    drs::PacketMolecule molecule;
    const bool hydroxyl = i < n;
    molecule.definitionName = hydroxyl ? "\xC2\xB0OH" : "O_2";
    molecule.charge = hydroxyl ? 0 : -1;
    if (hydroxyl) molecule.electronOccupancy = {2, 2, 2, 3, 0};
    for (auto& x : molecule.positionNm) x = coordinate(random);
    molecule.direction = {1, 0, 0};
    molecule.globalTimeNs = packet.captureTimeNs;
    molecule.decayTimeNs = -1;
    molecule.kineticEnergyEv = 0.0385;
    packet.molecules.push_back(molecule);
  }
  drs::LibraryEntry entry;
  entry.file = "packet-00000.txt";
  entry.physicsSeed = 1;
  entry.primaryParticle = packet.primaryParticle;
  entry.primaryEnergyEv = entry.energyDepositEv = 1000;
  entry.moleculeCount = packet.molecules.size();
  std::filesystem::create_directories(directory);
  std::ofstream packetFile(directory / entry.file, std::ios::binary);
  drs::Write(packetFile, packet);
  std::ofstream index(directory / "library.csv", std::ios::binary);
  drs::WriteLibraryIndex(index, {entry});
}

double ExpectedHydroxyl(double n, double seconds)
{
  const double volume = 6.02214076e23 * 64e-15;  // N_A V, molecules per (mol/L)
  double hydroxyl = n, superoxide = n;
  const int steps = 10000;
  for (int i = 0; i < steps; ++i)
  {
    const double cross = 1.07e10 * hydroxyl * superoxide / volume * seconds / steps;
    hydroxyl -= cross + 2 * 5.5e9 * hydroxyl * hydroxyl / volume * seconds / steps;
    superoxide -= cross;
  }
  return hydroxyl;
}

void Check(const std::string& path, double n, double milliseconds, double tolerance)
{
  std::ifstream in(path);
  if (!in) throw std::runtime_error("cannot open " + path);
  std::string line;
  double left = -1;  // the last OH row is the endpoint
  while (std::getline(in, line))
  {
    const auto name = line.find(",\xC2\xB0OH^0,");
    if (name != std::string::npos) left = std::atof(line.c_str() + name + 8);
  }
  if (left < 0) throw std::runtime_error("no OH row in " + path);
  const double expected = n - ExpectedHydroxyl(n, milliseconds * 1e-3), reacted = n - left;
  std::printf("OH reacted: %.0f, rate equations: %.1f\n", reacted, expected);
  if (std::abs(reacted - expected) > tolerance * expected) throw std::runtime_error("outside the tolerance");
}

}  // namespace

int main(int argc, char** argv)
{
  try
  {
    const std::string command = argc > 1 ? argv[1] : "";
    if (command == "make" && argc == 4)
      Make(argv[2], std::atoi(argv[3]));
    else if (command == "check" && argc == 6)
      Check(argv[2], std::atof(argv[3]), std::atof(argv[4]), std::atof(argv[5]));
    else
      throw std::runtime_error("usage: make <dir> <n> | check <species.csv> <n> <ms> <tolerance>");
  }
  catch (const std::exception& error)
  {
    std::fprintf(stderr, "UniformBox: %s\n", error.what());
    return 1;
  }
  return 0;
}
