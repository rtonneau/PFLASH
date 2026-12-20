# Runs one doseCutoff `history` and checks its outputs.
#   -DHISTORY=<exe> -DWORK_DIR=<dir> -DLIBRARY=<dir> -DCONFIG=<lines>
#       (inputs: see HistoryTestInput.cmake; CONFIG must set mode = doseCutoff)
#   [-DEXPECT_STEADY_STATE=ON]  the steady-state stop must have fired, with
#                               extrapolated rows in species.csv
#   [-DEXPECT_TRACKS=<K>]       trackCount stop: exactly K arrivals
#   [-DEXPECT_POST_BEAM=ON]     postBeamNs > 0 with ageGridArrivals = last: the
#                               last species.csv row is the chemistry end, beam-off
#                               is a row too, and species_age.csv holds only the
#                               last arrival
#   [-DMIN_HO2_SHARE=<%> -DMAX_HO2_SHARE=<%>]  HO2 / (HO2 + O2-) at the last time
#   [-DEXPECT_CHEMISTRY=<name>]  chemistryNetwork in ledger.json
# The history itself fails on any activation, end or energy check; this script
# checks that it said so, and what it wrote.
include("${CMAKE_CURRENT_LIST_DIR}/HistoryTestInput.cmake")

execute_process(
  COMMAND "${HISTORY}" --config "${historyConfig}" --output "${historyOutput}"
  RESULT_VARIABLE result
  OUTPUT_VARIABLE out
  ERROR_VARIABLE err)
file(WRITE "${WORK_DIR}/history.log" "${out}\n--- stderr ---\n${err}")
if(NOT result EQUAL 0)
  message(FATAL_ERROR "history failed (${result}):\n${err}\n${out}")
endif()
string(REGEX MATCH "HISTORY_DONE[^\n]*" doneLine "${out}")
if(doneLine STREQUAL "")
  message(FATAL_ERROR "history printed no HISTORY_DONE line:\n${out}")
endif()
message(STATUS "${doneLine}")
if(NOT doneLine MATCHES " mode=doseCutoff " OR NOT doneLine MATCHES " wallTime_s=")
  message(FATAL_ERROR "the HISTORY_DONE line is not a doseCutoff one")
endif()

foreach(file species.csv species_age.csv activations.csv ledger.json)
  if(NOT EXISTS "${historyOutput}/${file}")
    message(FATAL_ERROR "history did not write ${file}")
  endif()
endforeach()

# ledger.json: the activation, end and energy checks passed.
file(READ "${historyOutput}/ledger.json" ledger)
set(ledgerChecks "\"allPassed\": true" "\"chemistryRan\": true" "\"allLiveAtEndTime\": true"
                 "\"counterMatchesLive\": true" "\"allInsideBox\": true" "\"targetReached\": true"
                 "\"overshootBelowOneTrack\": true" "\"beamOffHoldsEverySource\": true"
                 "\"injectedMatchesSchedule\": true" "\"hitFraction\": " "\"meanDepositPerLaunched_eV\": "
                 "\"launchedRate_Hz\": " "\"packetRate_Hz\": ")
if(EXPECT_STEADY_STATE)
  list(APPEND ledgerChecks "\"reached\": true" "\"stoppedEarly\": true")
else()
  list(APPEND ledgerChecks "\"stoppedEarly\": false")
endif()
if(EXPECT_CHEMISTRY)
  list(APPEND ledgerChecks "\"chemistryNetwork\": \"${EXPECT_CHEMISTRY}\"")
endif()
foreach(check ${ledgerChecks})
  string(FIND "${ledger}" "${check}" found)
  if(found EQUAL -1)
    message(FATAL_ERROR "ledger.json lacks ${check}")
  endif()
endforeach()

# activations.csv: observed activation time = expected for every activated
# source (a source after a steady-state stop is never observed: empty field).
file(STRINGS "${historyOutput}/activations.csv" activationLines)
list(POP_FRONT activationLines activationHeader)
list(LENGTH activationLines sourceCount)
string(REGEX MATCH "\"arrivalCount\": ([0-9]+)" arrivalMatch "${ledger}")
if(NOT CMAKE_MATCH_1 EQUAL sourceCount)
  message(FATAL_ERROR "activations.csv has ${sourceCount} rows, ledger.json arrivalCount '${CMAKE_MATCH_1}'")
endif()
set(observedCount 0)
foreach(line IN LISTS activationLines)
  string(REPLACE "," ";" fields "${line}")
  list(GET fields 6 expected)
  list(GET fields 7 observed)
  if(NOT observed STREQUAL "")
    if(NOT observed STREQUAL expected)
      message(FATAL_ERROR "activation observed at '${observed}', expected '${expected}': ${line}")
    endif()
    math(EXPR observedCount "${observedCount} + 1")
  elseif(NOT EXPECT_STEADY_STATE)
    message(FATAL_ERROR "a source was never observed: ${line}")
  endif()
endforeach()

# species.csv: the dose header; the last row is at beam-off; extrapolated rows
# exist exactly when the steady state was reached.
file(STRINGS "${historyOutput}/species.csv" lines ENCODING UTF-8)
list(POP_FRONT lines header)
set(expectedHeader "timeNs,species,count,energyDepositEv,doseGy,gCumulativePer100eV,gFinalPer100eV,extrapolated")
if(NOT header STREQUAL expectedHeader)
  message(FATAL_ERROR "species.csv: unexpected header '${header}'")
endif()
set(extrapolatedRows 0)
foreach(line IN LISTS lines)
  if(line MATCHES ",1$")
    math(EXPR extrapolatedRows "${extrapolatedRows} + 1")
  elseif(NOT line MATCHES ",0$")
    message(FATAL_ERROR "species.csv: no extrapolated flag: ${line}")
  endif()
endforeach()
if(EXPECT_STEADY_STATE AND extrapolatedRows EQUAL 0)
  message(FATAL_ERROR "species.csv has no extrapolated row after a steady-state stop")
endif()
if(NOT EXPECT_STEADY_STATE AND NOT extrapolatedRows EQUAL 0)
  message(FATAL_ERROR "species.csv has ${extrapolatedRows} extrapolated rows without a steady-state stop")
endif()
list(GET lines -1 lastLine)
string(REGEX REPLACE ",.*" "" lastTime "${lastLine}")
string(REGEX MATCH "\"beamOff_ns\": ([0-9.eE+-]+)" beamOffMatch "${ledger}")
set(beamOffTime "${CMAKE_MATCH_1}")
string(REGEX MATCH "\"chemistryEnd_ns\": ([0-9.eE+-]+)" endMatch "${ledger}")
set(endTime "${CMAKE_MATCH_1}")
# Both files write reals with 17 significant digits.
if(NOT lastTime STREQUAL endTime)
  message(FATAL_ERROR "the last species.csv time is ${lastTime}, the chemistry end is '${endTime}'")
endif()
if(EXPECT_POST_BEAM)
  if(beamOffTime STREQUAL endTime)
    message(FATAL_ERROR "postBeamNs > 0, yet beam-off (${beamOffTime}) is the chemistry end")
  endif()
  set(beamOffRow FALSE)
  foreach(line IN LISTS lines)
    if(line MATCHES "^${beamOffTime},")
      set(beamOffRow TRUE)
      break()
    endif()
  endforeach()
  if(NOT beamOffRow)
    message(FATAL_ERROR "species.csv has no row at beam-off (${beamOffTime} ns)")
  endif()
elseif(NOT lastTime STREQUAL beamOffTime)
  message(FATAL_ERROR "the last species.csv time is ${lastTime}, beam-off is '${beamOffTime}'")
endif()
if(DEFINED EXPECT_TRACKS)
  if(NOT sourceCount EQUAL EXPECT_TRACKS)
    message(FATAL_ERROR "trackCount ${EXPECT_TRACKS}: ${sourceCount} arrivals")
  endif()
  foreach(check "\"stopRule\": \"trackCount\"" "\"trackCount\": ${EXPECT_TRACKS}")
    string(FIND "${ledger}" "${check}" found)
    if(found EQUAL -1)
      message(FATAL_ERROR "ledger.json lacks ${check}")
    endif()
  endforeach()
endif()

file(STRINGS "${historyOutput}/species_age.csv" ageLines ENCODING UTF-8)
list(GET ageLines 0 ageHeader)
if(NOT ageHeader STREQUAL
   "arrivalIndex,ageNs,timeNs,species,count,energyDepositEv,doseGy,gCumulativePer100eV,gFinalPer100eV")
  message(FATAL_ERROR "species_age.csv: unexpected header '${ageHeader}'")
endif()
if(EXPECT_POST_BEAM)
  # Only the last arrival's grid, up to the chemistry end (ages up to postBeamNs).
  list(POP_FRONT ageLines)
  list(LENGTH ageLines ageRowCount)
  if(ageRowCount EQUAL 0)
    message(FATAL_ERROR "species_age.csv has no post-beam row")
  endif()
  math(EXPR lastArrival "${sourceCount} - 1")
  foreach(line IN LISTS ageLines)
    if(NOT line MATCHES "^${lastArrival},")
      message(FATAL_ERROR "species_age.csv: a row of another arrival than ${lastArrival}: ${line}")
    endif()
  endforeach()
endif()

string(REGEX MATCH " molecules=([0-9]+)" moleculeMatch "${doneLine}")
message(STATUS "doseCutoff: ${sourceCount} sources (${observedCount} observed), ${CMAKE_MATCH_1} molecules, "
               "${extrapolatedRows} extrapolated rows")

# Acid-base balance of HO2 / O2- in the last species.csv rows.
if(DEFINED MAX_HO2_SHARE)
  set(ho2 -1)
  set(o2m -1)
  foreach(line IN LISTS lines)
    string(REPLACE "," ";" fields "${line}")
    list(GET fields 0 rowTime)
    list(GET fields 1 rowSpecies)
    list(GET fields 2 rowCount)
    if(rowTime STREQUAL lastTime)
      if(rowSpecies MATCHES "^HO_2.*\\^0$")
        set(ho2 ${rowCount})
      elseif(rowSpecies STREQUAL "O_2^-1")
        set(o2m ${rowCount})
      endif()
    endif()
  endforeach()
  math(EXPR superoxide "${ho2} + ${o2m}")
  if(ho2 LESS 0 OR o2m LESS 0 OR superoxide LESS 50)
    message(FATAL_ERROR "too little HO2 + O2- to test the acid-base balance: ${ho2} + ${o2m}")
  endif()
  math(EXPR share "100 * ${ho2} / ${superoxide}")
  message(STATUS "HO2 share ${share} % (${ho2} of ${superoxide})")
  if(share LESS MIN_HO2_SHARE OR share GREATER MAX_HO2_SHARE)
    message(FATAL_ERROR "HO2 share ${share} % is outside ${MIN_HO2_SHARE} to ${MAX_HO2_SHARE} %")
  endif()
endif()
