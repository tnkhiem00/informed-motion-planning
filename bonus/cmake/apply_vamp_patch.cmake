execute_process(
  COMMAND git apply --reverse --check "${PATCH_FILE}"
  WORKING_DIRECTORY "${SOURCE_DIR}"
  RESULT_VARIABLE already_applied
  OUTPUT_QUIET ERROR_QUIET)
if(already_applied EQUAL 0)
  return()
endif()

execute_process(
  COMMAND git apply --check "${PATCH_FILE}"
  WORKING_DIRECTORY "${SOURCE_DIR}"
  RESULT_VARIABLE can_apply
  OUTPUT_VARIABLE apply_output
  ERROR_VARIABLE apply_error)
if(NOT can_apply EQUAL 0)
  message(FATAL_ERROR "VAMP patch does not match pinned source: ${apply_output}${apply_error}")
endif()
execute_process(
  COMMAND git apply "${PATCH_FILE}"
  WORKING_DIRECTORY "${SOURCE_DIR}"
  RESULT_VARIABLE applied)
if(NOT applied EQUAL 0)
  message(FATAL_ERROR "Failed to apply VAMP profiler patch")
endif()
