#ifndef DRS_PARTNER_SEARCH_HH
#define DRS_PARTNER_SEARCH_HH

// Three corrections to the IRT_syn partner search of Geant4 11.4.3. Its stepper
// (G4DNAIndependentReactionTimeStepper) samples the reaction times of all pairs
// only when the scheduler's interaction flag is set, and only for partners
// closer than 0.5 um, the distance that matters for 1 us.
//
// 1. G4DNAScavengerProcess clears the flag after a reaction with H3O+, OH- or
//    H2O of the bulk, so the new molecule never gets a partner until something
//    else sets the flag. ResamplingScavengerProcess sets it again.
// 2. Without interactions the search is never repeated, so over 1 ms partners
//    that started further away than 0.5 um are missed (about 35 % too few
//    reactions). PartnerSearchClock repeats it at a fixed interval.
// 3. G4ChemReboundTransportation ends the step early when one of the two
//    molecules of the next reaction may reach a wall first. All pairs are then
//    sampled again and that reaction is lost, so reactions near the walls are
//    too rare. UnlimitedReboundTransportation never limits the step: the moves
//    are folded back into the box anyway.
//
// Check: HistoryUniform tests (molecules placed evenly, against the rate
// equations).

#include "G4ChemReboundTransportation.hh"
#include "G4DNAScavengerProcess.hh"
#include "G4ParticleChange.hh"
#include "G4VITProcess.hh"

namespace drs
{

class ResamplingScavengerProcess : public G4DNAScavengerProcess
{
 public:
  // makesMolecule: the reaction has a product that is not a bulk species.
  ResamplingScavengerProcess(const G4DNABoundingBox& box, G4bool makesMolecule);
  G4VParticleChange* PostStepDoIt(const G4Track& track, const G4Step& step) override;

 private:
  G4bool fMakesMolecule;
};

// Proposes the next multiple of `interval` to every molecule and does nothing
// to them; the step it causes is an interaction step, so all pairs are sampled
// again.
class PartnerSearchClock : public G4VITProcess
{
 public:
  explicit PartnerSearchClock(G4double interval);

  G4double PostStepGetPhysicalInteractionLength(const G4Track& track, G4double,
                                                G4ForceCondition* condition) override;
  G4VParticleChange* PostStepDoIt(const G4Track& track, const G4Step&) override;

  G4double AtRestGetPhysicalInteractionLength(const G4Track&, G4ForceCondition*) override { return -1.0; }
  G4VParticleChange* AtRestDoIt(const G4Track&, const G4Step&) override { return nullptr; }
  G4double AlongStepGetPhysicalInteractionLength(const G4Track&, G4double, G4double, G4double&,
                                                 G4GPILSelection*) override { return -1.0; }
  G4VParticleChange* AlongStepDoIt(const G4Track&, const G4Step&) override { return nullptr; }

 private:
  G4double fInterval;
  G4ParticleChange fParticleChange;
};

class UnlimitedReboundTransportation : public G4ChemReboundTransportation
{
 public:
  using G4ChemReboundTransportation::G4ChemReboundTransportation;
  G4double AlongStepGetPhysicalInteractionLength(const G4Track& track, G4double previousStepSize,
                                                 G4double currentMinimumStep, G4double& currentSafety,
                                                 G4GPILSelection* selection) override;
};

}  // namespace drs

#endif
