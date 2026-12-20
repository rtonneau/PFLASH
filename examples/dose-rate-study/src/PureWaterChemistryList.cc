#include "PureWaterChemistryList.hh"

#include "ChemistryTypes.hh"
#include "PartnerSearch.hh"
#include "PureWaterReactions.hh"
#include "Tonneau2025Reactions.hh"
#include "UhdrExampleReactions.hh"

#include "G4ChemDissociationChannels_option1.hh"
#include "G4DNABoundingBox.hh"
#include "G4DNABrownianTransportation.hh"
#include "G4DNAChemistryManager.hh"
#include "G4DNAElectronHoleRecombination.hh"
#include "G4DNAElectronSolvation.hh"
#include "G4DNAIndependentReactionTimeModel.hh"
#include "G4DNAMolecularDissociation.hh"
#include "G4DNAMolecularReactionTable.hh"
#include "G4DNASancheExcitationModel.hh"
#include "G4DNAScavengerMaterial.hh"
#include "G4DNAScavengerProcess.hh"
#include "G4DNAVibExcitation.hh"
#include "G4DNAWaterDissociationDisplacer.hh"
#include "G4Electron.hh"
#include "G4Exception.hh"
#include "G4H2O.hh"
#include "G4MolecularConfiguration.hh"
#include "G4MoleculeDefinition.hh"
#include "G4MoleculeTable.hh"
#include "G4PhysicsListHelper.hh"
#include "G4ProcessManager.hh"
#include "G4ProcessTable.hh"
#include "G4Scheduler.hh"
#include "G4SystemOfUnits.hh"

#include <algorithm>
#include <cmath>
#include <vector>

namespace drs
{

namespace
{

const G4MolecularConfiguration* Conf(const G4String& name)
{
  auto* configuration = G4MoleculeTable::Instance()->GetConfiguration(name, false);
  if (configuration == nullptr)
    G4Exception("PureWaterChemistryList", "DRS_MISSING_SPECIES", FatalException,
                ("unknown species configuration: " + name).c_str());
  return configuration;
}

struct Network
{
  const char* name;
  void (*buildReactions)(G4DNAMolecularReactionTable*);
  ChemistryTypes::BulkReactionList (*buildBulkReactions)();
  void (*constructMolecules)();  // extra molecules, or nullptr
};

const Network& FindNetwork(const std::string& name)
{
  static const Network networks[] = {
    {"PureWater", &PureWaterReactions::BuildPureWaterReactions, &PureWaterReactions::BuildPureWaterBulkReactions,
     nullptr},
    {"UhdrExample", &UhdrExampleReactions::BuildUhdrExampleReactions,
     &UhdrExampleReactions::BuildUhdrExampleBulkReactions, nullptr},
    {"Tonneau2025", &Tonneau2025Reactions::BuildTonneau2025Reactions,
     &Tonneau2025Reactions::BuildTonneau2025BulkReactions, &Tonneau2025Reactions::ConstructTonneau2025Molecules}};
  for (const auto& network : networks)
    if (name == network.name) return network;
  G4Exception("PureWaterChemistryList", "DRS_CHEMISTRY", FatalErrorInArgument,
              ("unknown chemistry: " + name).c_str());
  return networks[0];
}

// Same conversion as the main project's DnaChemistryList (MakeBulkReactionData).
G4DNAMolecularReactionData* MakeBulkReactionData(const G4MolecularConfiguration* molecule,
                                                 const ChemistryTypes::BulkReaction& reaction, bool legacy)
{
  auto* data = new G4DNAMolecularReactionData(reaction.rate, molecule, Conf(reaction.partner));
  for (const auto& product : reaction.products) data->AddProduct(Conf(product));
  // Types 6, 7 and 8 stay unset unless legacy: see RegisterBulkReactionProcesses.
  if (legacy && reaction.reactionType != 0 &&
      (reaction.reactionType != 1 || ChemistryTypes::PartialReactionsEnabled()))
    data->SetReactionType(reaction.reactionType);
  return data;
}

// ---- Fast-equilibrium treatment (bulkReactions = fast) -----------------------
// Near neutral pH one form of each pair is rare (HO2 0.6 %, HO2- and O- about
// 0.002 % at pH 7) and lives microseconds or less. The full treatment spends
// nearly all its time on the main form briefly turning into the rare one. Here
// the main form does not convert; a rare form made by a reaction still does, at
// its own rate. What the skipped excursions would do is lost, except for the
// dismutation of O2-, which goes almost only through HO2: O2- + O2- gets the
// rate of the mixture. For the other reactions the rare forms add below 1 %.

struct AcidBasePair
{
  G4String acid, base;
};

const std::vector<AcidBasePair>& AcidBasePairs()
{
  static const G4String degreeSign = "\xC2\xB0";
  static const std::vector<AcidBasePair> pairs = {
    {"HO2" + degreeSign, "O2m"}, {"H2O2", "HO2m"}, {degreeSign + "OH", "Om"}};
  return pairs;
}

bool Makes(const ChemistryTypes::BulkReaction& reaction, const G4String& product)
{
  return std::find(reaction.products.begin(), reaction.products.end(), product) != reaction.products.end();
}

// First-order rate at which `from` turns into `to` in the bulk.
G4double ConversionRate(const ChemistryTypes::BulkReactionList& list, const G4String& from, const G4String& to,
                        G4double pH)
{
  G4double rate = 0;
  for (const auto& entry : list)
    if (entry.molecule == from)
      for (const auto& reaction : entry.reactions)
        if (Makes(reaction, to))
        {
          if (reaction.partner == "H3Op(B)")
            rate += reaction.rate * std::pow(10.0, -pH) * mole / liter;
          else if (reaction.partner == "OHm(B)")
            rate += reaction.rate * std::pow(10.0, pH - 14.0) * mole / liter;
          else
            rate += reaction.rate;  // H2O: first order
        }
  return rate;
}

G4double AcidFraction(const ChemistryTypes::BulkReactionList& list, const AcidBasePair& pair, G4double pH)
{
  const G4double toAcid = ConversionRate(list, pair.base, pair.acid, pH);
  return toAcid / (toAcid + ConversionRate(list, pair.acid, pair.base, pH));
}

ChemistryTypes::BulkReactionList FastBulkReactions(ChemistryTypes::BulkReactionList list, G4double pH)
{
  const auto full = list;
  for (const auto& pair : AcidBasePairs())
  {
    const G4double acid = AcidFraction(full, pair, pH);
    if (std::min(acid, 1 - acid) > 0.02)
      G4Exception("PureWaterChemistryList", "DRS_FAST_BULK", FatalErrorInArgument,
                  ("both forms of " + pair.acid + "/" + pair.base + " exceed 2 % at this pH: use bulkReactions = full").c_str());
    const G4String& mainForm = acid > 0.5 ? pair.acid : pair.base;
    const G4String& rareForm = acid > 0.5 ? pair.base : pair.acid;
    for (auto& entry : list)
      if (entry.molecule == mainForm)
        entry.reactions.erase(std::remove_if(entry.reactions.begin(), entry.reactions.end(),
                                             [&](const auto& reaction) { return Makes(reaction, rareForm); }),
                              entry.reactions.end());
  }
  list.erase(std::remove_if(list.begin(), list.end(), [](const auto& entry) { return entry.reactions.empty(); }),
             list.end());
  return list;
}

// Replaces the O2- + O2- rate by that of the HO2/O2- mixture at this pH. Rates
// are k in rate = k [A][B], also for A = B, as everywhere in the tables.
void SetFastDismutation(G4DNAMolecularReactionTable* table, const ChemistryTypes::BulkReactionList& bulk, G4double pH)
{
  const auto& pair = AcidBasePairs().front();
  const auto* acid = Conf(pair.acid);
  const auto* base = Conf(pair.base);
  const G4double ratio = 1 / (1 / AcidFraction(bulk, pair, pH) - 1);  // [HO2] / [O2-]
  auto* own = const_cast<G4DNAMolecularReactionData*>(table->GetReactionData(base, base));
  const G4double rate = own->GetObservedReactionRateConstant() +
                        ratio * table->GetReactionData(acid, base)->GetObservedReactionRateConstant() +
                        ratio * ratio * table->GetReactionData(acid, acid)->GetObservedReactionRateConstant();
  own->SetObservedReactionRateConstant(rate);
  own->ComputeEffectiveRadius();
  G4cout << "Fast acid-base treatment: HO2/O2- = " << ratio << ", O2- + O2- rate "
         << rate / (1e-3 * m3 / (mole * s)) << " /M/s" << G4endl;
}

}  // namespace

PureWaterChemistryWorld::PureWaterChemistryWorld(G4double reservoirHalfSide, const PureWaterMedium& medium)
  : fReservoirHalfSide(reservoirHalfSide), fMedium(medium)
{
  if (!(reservoirHalfSide > 0))
    G4Exception("PureWaterChemistryWorld", "DRS_RESERVOIR", FatalErrorInArgument,
                "the bulk reservoir half side must be positive");
  if (medium.acidBaseBuffer && !(medium.pH > 0 && medium.pH < 14))
    G4Exception("PureWaterChemistryWorld", "DRS_PH", FatalErrorInArgument, "pH must be in (0, 14)");
  if (!(medium.o2Molar >= 0))
    G4Exception("PureWaterChemistryWorld", "DRS_O2", FatalErrorInArgument, "bulk O2 must not be negative");
  ConstructChemistryBoundary();
}

void PureWaterChemistryWorld::ConstructChemistryBoundary()
{
  const G4double h = fReservoirHalfSide;
  // G4DNABoundingBox order: xhi xlo yhi ylo zhi zlo.
  fpChemistryBoundary = std::make_unique<G4DNABoundingBox>(G4DNABoundingBox{h, -h, h, -h, h, -h});
}

void PureWaterChemistryWorld::ConstructChemistryComponents()
{
  // Constants of the Geant4 UHDR ChemistryWorld, as in the main project's
  // DnaChemistryWorld: water, the pH buffer (0 without it) and bulk O2 (the
  // "O2" configuration, the partner of the e_aq/H/Om + O2 bulk reactions).
  const G4double pKw = 14.0;
  const G4double waterConcentration_M = 55.3;
  const G4double pH = fMedium.pH;
  fpChemicalComponent.clear();
  fpChemicalComponent[Conf("H2O(B)")] = waterConcentration_M / (mole * liter);
  fpChemicalComponent[Conf("H3Op(B)")] = fMedium.acidBaseBuffer ? std::pow(10.0, -pH) / (mole * liter) : 0.0;
  fpChemicalComponent[Conf("OHm(B)")] = fMedium.acidBaseBuffer ? std::pow(10.0, -(pKw - pH)) / (mole * liter) : 0.0;
  if (fMedium.o2Molar > 0) fpChemicalComponent[Conf("O2")] = fMedium.o2Molar / (mole * liter);
}

PureWaterChemistryList::PureWaterChemistryList(const PureWaterMedium& medium, G4double reservoirHalfSide)
  : G4VUserChemistryList(true),
    fWorld(std::make_unique<PureWaterChemistryWorld>(reservoirHalfSide, medium))
{
  // The flag above marks this object as a G4VPhysicsConstructor, so the
  // chemistry manager releases it instead of deleting it (the physics list
  // owns it).
  G4DNAChemistryManager::Instance()->SetChemistryList(this);
  // IRT_syn: the partially diffusion-controlled pairs are type 1. Set before
  // any builder runs.
  ChemistryTypes::SetPartialReactionsEnabled(true);
}

PureWaterChemistryList::~PureWaterChemistryList() = default;

const PureWaterMedium& PureWaterChemistryList::GetMedium() const
{
  return fWorld->GetMedium();
}

void PureWaterChemistryList::ConstructMolecule()
{
  G4ChemDissociationChannels_option1::ConstructMolecule();
  // Required by G4DNAScavengerProcess (member init: GetConfiguration("H2O")).
  if (G4MoleculeTable::Instance()->GetConfiguration("H2O", false) == nullptr)
    G4MoleculeTable::Instance()->CreateConfiguration("H2O", G4H2O::Definition());
  if (const auto construct = FindNetwork(fWorld->GetMedium().chemistry).constructMolecules) construct();
}

void PureWaterChemistryList::ConstructDissociationChannels()
{
  G4ChemDissociationChannels_option1::ConstructDissociationChannels();
}

void PureWaterChemistryList::ConstructReactionTable(G4DNAMolecularReactionTable* reactionTable)
{
  // The bulk composition is set here, before the G4DNAScavengerMaterial reads it.
  fWorld->ConstructChemistryComponents();
  // No mesoscopic stage, so the bulk reactions stay out of the reaction table
  // (the particle-based stage uses them only through G4DNAScavengerProcess).
  const auto& medium = fWorld->GetMedium();
  const auto& network = FindNetwork(medium.chemistry);
  network.buildReactions(reactionTable);
  if (medium.fastBulk) SetFastDismutation(reactionTable, network.buildBulkReactions(), medium.pH);
}

void PureWaterChemistryList::ConstructTimeStepModel(G4DNAMolecularReactionTable* /*reactionTable*/)
{
  RegisterTimeStepModel(new G4DNAIndependentReactionTimeModel(), 0);
}

void PureWaterChemistryList::ConstructProcess()
{
  auto* helper = G4PhysicsListHelper::GetPhysicsListHelper();

  // Extend the Sanche vibrational-excitation model down to thermal energies.
  if (auto* vib = dynamic_cast<G4DNAVibExcitation*>(
          G4ProcessTable::GetProcessTable()->FindProcess("e-_G4DNAVibExcitation", "e-")))
    if (auto* sanche = dynamic_cast<G4DNASancheExcitationModel*>(vib->EmModel()))
      sanche->ExtendLowEnergyLimit(0.025 * eV);

  if (G4ProcessTable::GetProcessTable()->FindProcess("e-_G4DNAElectronSolvation", "e-") == nullptr)
    helper->RegisterProcess(new G4DNAElectronSolvation("e-_G4DNAElectronSolvation"),
                            G4Electron::Definition());

  auto iterator = G4MoleculeTable::Instance()->GetDefintionIterator();
  iterator.reset();
  while (iterator())
  {
    G4MoleculeDefinition* molecule = iterator.value();
    if (molecule != G4H2O::Definition())
    {
      helper->RegisterProcess(new G4DNABrownianTransportation(), molecule);
      if (fWorld->GetMedium().partnerSearchInterval > 0)
        molecule->GetProcessManager()->AddDiscreteProcess(
          new PartnerSearchClock(fWorld->GetMedium().partnerSearchInterval));
    }
    else
    {
      molecule->GetProcessManager()->AddRestProcess(new G4DNAElectronHoleRecombination(), 2);
      auto* dissociation = new G4DNAMolecularDissociation("H2O_DNAMolecularDecay");
      dissociation->SetDisplacer(molecule, new G4DNAWaterDissociationDisplacer);
      molecule->GetProcessManager()->AddRestProcess(dissociation, 1);
    }
  }

  RegisterBulkReactionProcesses();

  // Serial only. Initialize() runs ConstructReactionTable (bulk composition);
  // the time-step model, whose G4DNAMakeReaction caches the scheduler's
  // material in its constructor, is built later, when the chemistry first
  // runs, so the material installed here is the one it sees.
  G4DNAChemistryManager::Instance()->Initialize();
  if (G4Scheduler::Instance()->GetScavengerMaterial() == nullptr)
  {
    auto material = std::make_unique<G4DNAScavengerMaterial>(fWorld.get());
    material->SetCounterAgainstTime();
    G4Scheduler::Instance()->SetScavengerMaterial(std::move(material));
  }
}

void PureWaterChemistryList::RegisterBulkReactionProcesses()
{
  auto* helper = G4PhysicsListHelper::GetPhysicsListHelper();
  // One process per reaction, all type 0, for two reasons (Geant4 11.4.3):
  // - G4DNAScavengerProcess fires a reaction of type 6, 7 or 8 (the HO2/O2-,
  //   H2O2/HO2- and OH/O- pairs) only while its G4ChemEquilibrium is on. That
  //   needs the bulk reactions in the reaction table, and lasts 10 us after
  //   the last other reaction of the pair. Other types always fire.
  // - With several partners in one process, it picks a partner with probability
  //   k_i/K and then samples the time with k_i, not K, so partners of similar
  //   rate act too slowly. Separate processes compete correctly.
  // Registered on each configuration's own definition (OHm, Om, HO2m, O2m and
  // O3m have private definitions, see the main project's DnaChemistryList).
  const auto& medium = fWorld->GetMedium();
  auto bulkReactions = FindNetwork(medium.chemistry).buildBulkReactions();
  if (medium.fastBulk) bulkReactions = FastBulkReactions(bulkReactions, medium.pH);
  for (const auto& entry : bulkReactions)
  {
    const auto* molecule = Conf(entry.molecule);
    auto* definition = const_cast<G4MoleculeDefinition*>(molecule->GetDefinition());
    const bool legacy = fWorld->GetMedium().legacyBulk;
    G4DNAScavengerProcess* process = nullptr;
    for (const auto& reaction : entry.reactions)
    {
      const bool first = process == nullptr;
      if (first || !legacy)
      {
        const bool makesMolecule =
          std::any_of(reaction.products.begin(), reaction.products.end(),
                      [](const G4String& product) { return product.find("(B)") == std::string::npos; });
        process = new ResamplingScavengerProcess(*fWorld->GetChemistryBoundary(), makesMolecule && !legacy);
        process->SetReaction(molecule, MakeBulkReactionData(molecule, reaction, legacy));
        // The helper accepts one process of this sub-type per molecule; the
        // others go to the process manager, as the discrete processes they are.
        if (first ? !helper->RegisterProcess(process, definition)
                  : definition->GetProcessManager()->AddDiscreteProcess(process) < 0)
          G4Exception("PureWaterChemistryList", "DRS_BULK_PROCESS", FatalException,
                      ("cannot register a bulk reaction of " + entry.molecule).c_str());
      }
      else
        process->SetReaction(molecule, MakeBulkReactionData(molecule, reaction, legacy));
    }
  }
}

}  // namespace drs
