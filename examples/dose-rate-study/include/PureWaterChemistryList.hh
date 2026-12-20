// PureWaterChemistryList: the chemical stage of the dose-rate study, the
// project's PureWater Chemistry (copied builder, PureWaterReactions.cc) at a
// fixed pH, with the IRT_syn time-step model and no mesoscopic stage.
//
// Built the same way as the main project's DnaChemistryList (the reference
// for this copy), without its messengers, Chemistry registry or meso stage:
//   - molecules and water dissociation: G4ChemDissociationChannels_option1
//     (the same set as G4EmDNAChemistry_option3), plus an "H2O" configuration
//     that G4DNAScavengerProcess needs;
//   - reaction table: PureWaterReactions::BuildPureWaterReactions, with the
//     partially diffusion-controlled pairs as type 1 (IRT_syn);
//   - bulk reactions (acid-base buffer against H2O, H3Op(B), OHm(B), and the
//     dissolved-O2 reactions, inert here because the bulk holds no O2): one
//     G4DNAScavengerProcess per molecule plus a G4DNAScavengerMaterial built
//     from PureWaterChemistryWorld and installed in the G4Scheduler before the
//     time-step model exists (G4DNAMakeReaction caches it in its constructor).
//   - processes: electron solvation, the Sanche vibrational-excitation
//     extension, Brownian transport for every molecule but H2O, H2O
//     electron-hole recombination and dissociation, as option3 does.
//
// Bulk reservoir volume: G4DNAScavengerMaterial holds floor(N_A c V) bulk
// molecules and G4DNAScavengerProcess divides by V again. In the 4 um box this
// study tracks, pH 7 gives floor(3.85) = 3 H3O+ and OH-, a 22 % low buffer
// rate. Neither class uses the volume for anything else, and H3Op(B), OHm(B)
// and H2O(B) are never depleted (G4DNAScavengerMaterial::Reduce... ignores
// them), so the bulk is given its own large reservoir volume (default half
// side 500 um, the main project's water box): the buffer then acts at the
// nominal concentrations. Bulk O2 (PureWaterMedium::o2Molar > 0) uses the
// same reservoir: G4DNAScavengerMaterial does deplete it, one molecule per
// reaction, but 1 Gy consumes about 0.3 uM of the 270 uM of air-saturated
// water, so the reservoir concentration stays nominal either way.
//
// PureWaterMedium::acidBaseBuffer = false sets H3Op(B) and OHm(B) to 0
// (unbuffered water): G4DNAScavengerProcess skips a bulk partner with no
// molecule, and the H2O-partner reactions (hydrolysis) stay.
#pragma once

#include <memory>
#include <string>

#include "G4VChemistryWorld.hh"
#include "G4VPhysicsConstructor.hh"
#include "G4VUserChemistryList.hh"
#include "globals.hh"

namespace drs
{

// Reaction network and bulk composition of the water: the pH buffer and dissolved O2.
struct PureWaterMedium
{
  std::string chemistry = "PureWater";  // PureWater, UhdrExample or Tonneau2025 (adds HO3)
  bool legacyBulk = false;     // true: bulk reactions as before the acid-base fix (see .cc)
  bool fastBulk = false;       // true: fast-equilibrium treatment (see FastBulkReactions in the .cc)
  G4double partnerSearchInterval = 0;  // repeat the partner search at least this often; 0 = never
  G4double pH = 7.0;           // used only when acidBaseBuffer is true
  bool acidBaseBuffer = true;  // false: no H3Op(B), OHm(B)
  G4double o2Molar = 0;        // bulk O2, mol/L; 0 = none
};

class PureWaterChemistryWorld : public G4VChemistryWorld
{
 public:
  PureWaterChemistryWorld(G4double reservoirHalfSide, const PureWaterMedium& medium);
  void ConstructChemistryBoundary() override;
  void ConstructChemistryComponents() override;

  G4double GetReservoirHalfSide() const { return fReservoirHalfSide; }
  const PureWaterMedium& GetMedium() const { return fMedium; }

 private:
  G4double fReservoirHalfSide;
  PureWaterMedium fMedium;
};

class PureWaterChemistryList : public G4VUserChemistryList, public G4VPhysicsConstructor
{
 public:
  const PureWaterMedium& GetMedium() const;
  // reservoirHalfSide: half side of the bulk reservoir cube (see above).
  explicit PureWaterChemistryList(const PureWaterMedium& medium = {},
                                  G4double reservoirHalfSide = 500 * CLHEP::um);
  ~PureWaterChemistryList() override;

  // G4VUserChemistryList
  void ConstructMolecule() override;
  void ConstructDissociationChannels() override;
  void ConstructReactionTable(G4DNAMolecularReactionTable* reactionTable) override;
  void ConstructTimeStepModel(G4DNAMolecularReactionTable* reactionTable) override;

  // G4VPhysicsConstructor
  void ConstructParticle() override { ConstructMolecule(); }
  void ConstructProcess() override;

  const PureWaterChemistryWorld& GetChemistryWorld() const { return *fWorld; }

 private:
  void RegisterBulkReactionProcesses();

  std::unique_ptr<PureWaterChemistryWorld> fWorld;
};

}  // namespace drs
