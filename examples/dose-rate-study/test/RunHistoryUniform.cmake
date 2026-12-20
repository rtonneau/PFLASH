# Runs `history` on molecules placed evenly in the box and compares the OH that
# reacted with the rate equations (UniformBox.cc).
#   -DHISTORY=<exe> -DTOOL=<UniformBox> -DWORK_DIR=<dir> -DTREATMENT=<full|fast>
#   -DCOUNT=<n> -DMILLISECONDS=<t> -DTOLERANCE=<fraction>
file(REMOVE_RECURSE "${WORK_DIR}")
file(MAKE_DIRECTORY "${WORK_DIR}")
execute_process(COMMAND "${TOOL}" make "${WORK_DIR}/library" ${COUNT} COMMAND_ERROR_IS_FATAL ANY)
file(WRITE "${WORK_DIR}/schedule.txt" "# time_ns packet_index dx_um dy_um dz_um\n0 0 0 0 0\n")
file(WRITE "${WORK_DIR}/history.cfg" "mode = deterministic
libraryDir = ${WORK_DIR}/library
scheduleFile = ${WORK_DIR}/schedule.txt
endpointNs = ${MILLISECONDS}e6
halfBoxUm = 2
worldHalfSideUm = 3
chemistry = UhdrExample
bulkReactions = ${TREATMENT}
chemistrySeed = 500
")
execute_process(COMMAND "${HISTORY}" --config "${WORK_DIR}/history.cfg" --output "${WORK_DIR}/out"
  RESULT_VARIABLE result OUTPUT_VARIABLE out ERROR_VARIABLE err)
file(WRITE "${WORK_DIR}/history.log" "${out}\n--- stderr ---\n${err}")
if(NOT result EQUAL 0)
  message(FATAL_ERROR "history failed (${result}):\n${err}\n${out}")
endif()
execute_process(COMMAND "${TOOL}" check "${WORK_DIR}/out/species.csv" ${COUNT} ${MILLISECONDS} ${TOLERANCE}
  COMMAND_ERROR_IS_FATAL ANY)
