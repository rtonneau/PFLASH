/// \file UhdrExampleReactions.hh
/// Builds the UhdrExample Chemistry reaction network.
/// Dependencies: Geant4 plus ChemistryTypes; portable to Geant4 projects, not standard-library-only.
/// Thread safety: Build shared tables/molecules on the master before workers; returned bulk lists are caller-owned.
/// \brief The UhdrExample Chemistry: the water and O2 constants of the Geant4
/// 11.4.3 example extended/medical/dna/UHDR (Le et al. 2024, arXiv:2409.11993)
///
/// Source files in the example: ChemOxygenWaterBuilder.cc
/// (OxygenScavengerReaction, SecondOrderReactionExtended),
/// ChemPureWaterBuilder.cc (WaterScavengerReaction) and the scavenger
/// processes of EmDNAChemistry.cc.
///
/// Same reactions and reaction types as PureWater (PureWaterReactions.hh).
/// PureWater keeps older project constants for 7 of the 9 primary reactions;
/// here they are the example's. In M^-1 s^-1, PureWater -> UhdrExample:
///   H + H         1.2e10  -> 5.03e9     OH + OH       4.4e9   -> 5.5e9
///   e_aq + H      2.65e10 -> 2.50e10    e_aq + H2O2   1.41e10 -> 1.10e10
///   e_aq + e_aq   5.0e9   -> 6.36e9     OH + H        1.44e10 -> 1.55e10
///   H3Op + OHm    1.43e11 -> 1.13e11
///
/// Differences from the example itself:
///   - CO2, HCO3-, NO2-, NO3-, N2O and methanol reactions are left out. The
///     example's scavengers.in switches CO2 and HCO3- on by default.
///   - e_aq + H3Op(B) is 2.11e10, as in the example's scavenger process
///     (particle stage). Its reaction table (mesoscopic stage) has 2.25e10;
///     the driver shares one bulk list between both stages.
///   - e_aq/H/O- + O2 also act on tracked O2 and are then type 1, as in
///     PureWater; the example uses them only against bulk O2, as type 0.
///
/// Self-contained, project-agnostic unit: copy it with ChemistryTypes.hh.

#ifndef UhdrExampleReactions_h
#define UhdrExampleReactions_h 1

#include "chemistry/ChemistryTypes.hh"

class G4DNAMolecularReactionTable;

namespace UhdrExampleReactions
{
  /// Populates reactionTable with the ordinary (non-bulk) reactions. Raises a
  /// fatal G4Exception if a species is missing. Call after
  /// G4ChemDissociationChannels_option1::ConstructMolecule().
  /// Requires non-null reactionTable; entries use Geant4 internal rate units.
  /// Master-only construction; ownership of inserted reaction data passes to Geant4.
  void BuildUhdrExampleReactions(G4DNAMolecularReactionTable* reactionTable);

  /// The acid-base buffer against H3Op(B)/OHm(B)/H2O and the dissolved-O2
  /// reactions (inert at 0 concentration), as plain data.
  /// Returns caller-owned data with rates in Geant4 units; no kernel mutation.
  /// Allocation exceptions propagate.
  ChemistryTypes::BulkReactionList BuildUhdrExampleBulkReactions();
}  // namespace UhdrExampleReactions

#endif  // UhdrExampleReactions_h
