#include "PartnerSearch.hh"

#include "G4Scheduler.hh"
#include "G4Track.hh"

#include <cmath>

namespace drs
{

ResamplingScavengerProcess::ResamplingScavengerProcess(const G4DNABoundingBox& box, G4bool makesMolecule)
  : G4DNAScavengerProcess("G4DNAScavengerProcess", box), fMakesMolecule(makesMolecule)
{}

G4VParticleChange* ResamplingScavengerProcess::PostStepDoIt(const G4Track& track, const G4Step& step)
{
  auto* change = G4DNAScavengerProcess::PostStepDoIt(track, step);
  if (fMakesMolecule) G4Scheduler::Instance()->SetInteractionStep(true);
  return change;
}

G4double UnlimitedReboundTransportation::AlongStepGetPhysicalInteractionLength(
  const G4Track& track, G4double previousStepSize, G4double currentMinimumStep, G4double& currentSafety,
  G4GPILSelection* selection)
{
  const G4double length = G4ChemReboundTransportation::AlongStepGetPhysicalInteractionLength(
    track, previousStepSize, currentMinimumStep, currentSafety, selection);
  auto* state = G4VITProcess::GetState<G4ITTransportationState>();
  state->theInteractionTimeLeft = DBL_MAX;
  state->fCandidateEndGlobalTime = DBL_MAX;
  return length;
}

PartnerSearchClock::PartnerSearchClock(G4double interval)
  : G4VITProcess("PartnerSearchClock", fUserDefined), fInterval(interval)
{
  pParticleChange = &fParticleChange;
  enableAtRestDoIt = false;
  enableAlongStepDoIt = false;
  enablePostStepDoIt = true;
  SetProcessSubType(967);
  fProposesTimeStep = true;
}

G4double PartnerSearchClock::PostStepGetPhysicalInteractionLength(const G4Track& track, G4double,
                                                                  G4ForceCondition* condition)
{
  *condition = NotForced;
  const G4double now = track.GetGlobalTime();
  G4double wait = (std::floor(now / fInterval) + 1) * fInterval - now;
  if (wait < 1e-6 * fInterval) wait += fInterval;  // rounding: this tick has just passed
  return -wait;  // negative: a time, not a length
}

G4VParticleChange* PartnerSearchClock::PostStepDoIt(const G4Track& track, const G4Step&)
{
  fParticleChange.Initialize(track);
  return &fParticleChange;
}

}  // namespace drs
