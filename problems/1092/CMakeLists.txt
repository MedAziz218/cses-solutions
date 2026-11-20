set(CSES_DEFAULT_VARIANT "groups_of_four")

add_executable(problem_1092 main.cpp)

add_custom_target(test_1092
    COMMAND "${CMAKE_COMMAND}"
        "-DPROG=$<TARGET_FILE:problem_1092>"
        "-DTEST_DIR=${CMAKE_CURRENT_SOURCE_DIR}"
        "-DBINARY_DIR=${CMAKE_CURRENT_BINARY_DIR}"
        -P "${CMAKE_SOURCE_DIR}/cmake/test_runner.cmake"
    WORKING_DIRECTORY "${CMAKE_CURRENT_BINARY_DIR}"
    DEPENDS problem_1092
    COMMENT "Running tests for problem 1092..."
    VERBATIM
)
