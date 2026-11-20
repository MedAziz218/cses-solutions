# Register named standalone programs without changing existing per-problem files.
function(add_problem_variants problem_id source_dir binary_dir)
    file(GLOB variant_sources CONFIGURE_DEPENDS "${source_dir}/*.cpp")
    foreach(source IN LISTS variant_sources)
        if(IS_DIRECTORY "${source}")
            continue()
        endif()
        get_filename_component(filename "${source}" NAME)
        string(REGEX REPLACE "[.]cpp$" "" name "${filename}")
        if(NOT name MATCHES "^[A-Za-z][A-Za-z0-9_-]*$" OR name STREQUAL "main")
            continue()
        endif()
        set(program "problem_${problem_id}__${name}")
        set(test "test_${problem_id}__${name}")
        set(result_dir "${binary_dir}/solutions/${name}")
        file(MAKE_DIRECTORY "${result_dir}")
        add_executable("${program}" "${source}")
        set_target_properties("${program}" PROPERTIES
            RUNTIME_OUTPUT_DIRECTORY "${binary_dir}/solutions")
        add_custom_target("${test}"
            COMMAND "${CMAKE_COMMAND}"
                "-DPROG=$<TARGET_FILE:${program}>"
                "-DTEST_DIR=${source_dir}"
                "-DBINARY_DIR=${result_dir}"
                -P "${CMAKE_SOURCE_DIR}/cmake/test_runner.cmake"
            WORKING_DIRECTORY "${result_dir}"
            DEPENDS "${program}"
            COMMENT "Running tests for ${problem_id}/${name}..."
            VERBATIM
        )
    endforeach()
endfunction()
