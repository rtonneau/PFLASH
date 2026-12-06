# ReplayPackets: packet export (/phsp/packets/output, README "Packet export").
# Replays every history of PHSP with --physics option2 and the packet export on
# (2 threads), then checks:
#   - packets + skipped empty histories = histories replayed;
#   - library.csv, phsp-packets.csv and the packet files agree in count;
#   - the molecules of all packets = the pre-chemical products of all
#     histories in Histories.csv (ionised + excited + attached H2O + e_aq):
#     every precursor is in the box and in a packet;
#   - capture.json is a drs-capture-summary with the 2 um half side;
#   - the export is refused (exit 3) with --physics stage1 (packet tag).
#   -DREPLAY=<phsp-replay> -DDUMP=<phsp-dump> -DPHSP=<file.phsp> -DOUTPUT_DIR=<dir> -DBASE_SEED=<s>
foreach(var REPLAY DUMP PHSP OUTPUT_DIR BASE_SEED)
  if(NOT DEFINED ${var})
    message(FATAL_ERROR "RunReplayPackets.cmake: ${var} is not set")
  endif()
endforeach()
include(${CMAKE_CURRENT_LIST_DIR}/ReplayTestUtilities.cmake)

file(REMOVE_RECURSE "${OUTPUT_DIR}")
file(MAKE_DIRECTORY "${OUTPUT_DIR}")
phsp_histories_written("${PHSP}" historyCount)
phsp_write_replay_macro("${OUTPUT_DIR}/packets.mac" "${PHSP}" ${BASE_SEED} "/phsp/packets/output lib" "0 ${historyCount}")

execute_process(COMMAND "${REPLAY}" "${OUTPUT_DIR}/packets.mac" --threads 2 --physics option2 --output "${OUTPUT_DIR}/out"
                RESULT_VARIABLE result OUTPUT_VARIABLE out ERROR_VARIABLE err)
file(WRITE "${OUTPUT_DIR}/packets.log" "${out}\n--- stderr ---\n${err}")
if(NOT result EQUAL 0)
  message(FATAL_ERROR "packet export failed (${result}):\n${err}")
endif()
string(REGEX MATCH "REPLAY_DONE[^\r\n]*" done "${out}")
message(STATUS "${done}")
phsp_done_value("${done}" packets packets)
set(lib "${OUTPUT_DIR}/out/lib")

file(READ "${lib}/capture.json" summary)
string(JSON format GET "${summary}" format)
string(JSON half GET "${summary}" captureHalfSide_nm)
string(JSON skipped LENGTH "${summary}" skippedEmptyEvents)
if(NOT format STREQUAL "drs-capture-summary" OR NOT half EQUAL 2000)
  message(FATAL_ERROR "capture.json: format ${format}, captureHalfSide_nm ${half}")
endif()
math(EXPR total "${packets} + ${skipped}")
if(NOT total EQUAL historyCount)
  message(FATAL_ERROR "${packets} packets + ${skipped} skipped != ${historyCount} histories")
endif()

file(STRINGS "${lib}/library.csv" libraryRows)
list(LENGTH libraryRows libraryLines)
file(GLOB packetFiles "${lib}/packet-*.txt")
list(LENGTH packetFiles packetFileCount)
file(STRINGS "${lib}/phsp-packets.csv" mapRows)
list(LENGTH mapRows mapLines)
math(EXPR libraryLines "${libraryLines} - 1")
math(EXPR mapLines "${mapLines} - 1")
if(NOT libraryLines EQUAL packets OR NOT packetFileCount EQUAL packets OR NOT mapLines EQUAL packets)
  message(FATAL_ERROR "packets ${packets}, library.csv ${libraryLines}, files ${packetFileCount}, map ${mapLines}")
endif()

# Sum of moleculeCount (last column of phsp-packets.csv).
set(molecules 0)
list(REMOVE_AT mapRows 0)
foreach(row IN LISTS mapRows)
  string(REGEX MATCH "([0-9]+)$" count "${row}")
  math(EXPR molecules "${molecules} + ${count}")
endforeach()
# Sum of the pre-chemical columns of Histories.csv (columns 11 to 14).
file(STRINGS "${OUTPUT_DIR}/out/Histories.csv" historyRows)
list(REMOVE_AT historyRows 0)
set(precursors 0)
foreach(row IN LISTS historyRows)
  string(REPLACE "," ";" fields "${row}")
  foreach(i 10 11 12 13)
    list(GET fields ${i} value)
    math(EXPR precursors "${precursors} + ${value}")
  endforeach()
endforeach()
message(STATUS "packets ${packets}, skipped ${skipped}, molecules ${molecules}, pre-chemical products ${precursors}")
if(NOT molecules EQUAL precursors OR molecules EQUAL 0)
  message(FATAL_ERROR "packet molecules ${molecules} != pre-chemical products ${precursors}")
endif()

execute_process(COMMAND "${REPLAY}" "${OUTPUT_DIR}/packets.mac" --threads 1 --physics stage1 --output "${OUTPUT_DIR}/refused"
                RESULT_VARIABLE refused OUTPUT_QUIET ERROR_VARIABLE refusedErr)
if(NOT refused EQUAL 3 OR NOT refusedErr MATCHES "packets/output needs")
  message(FATAL_ERROR "the export with --physics stage1 should exit 3, got ${refused}: ${refusedErr}")
endif()
