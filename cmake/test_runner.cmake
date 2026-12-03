cmake_minimum_required(VERSION 3.16)

# Compatibility entry point for existing per-problem CMake test targets.
# Just invokes the same Python runner directly to avoid build-tool error cascades.
find_package(Python3 REQUIRED COMPONENTS Interpreter)
if(NOT DEFINED TEST_CASES)
    set(TEST_CASES "$ENV{CSES_TEST_CASES}")
endif()
execute_process(
    COMMAND "${Python3_EXECUTABLE}" "${CMAKE_CURRENT_LIST_DIR}/../scripts/test_runner.py"
        --program "${PROG}"
        --test-dir "${TEST_DIR}"
        --result-dir "${BINARY_DIR}"
        "--cases=${TEST_CASES}"
    RESULT_VARIABLE RESULT
)
if(NOT RESULT STREQUAL "0")
    message(FATAL_ERROR "Local tests failed; see diagnostics above.")
endif()
