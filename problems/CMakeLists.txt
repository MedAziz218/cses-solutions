# Discover numeric problem folders and optional standalone named solutions.
include("${CMAKE_SOURCE_DIR}/cmake/problem_variants.cmake")
file(GLOB PROBLEM_CMAKE_FILES CONFIGURE_DEPENDS
    RELATIVE "${CMAKE_CURRENT_SOURCE_DIR}"
    "[0-9]*/CMakeLists.txt"
)
list(SORT PROBLEM_CMAKE_FILES)

foreach(PROBLEM_CMAKE IN LISTS PROBLEM_CMAKE_FILES)
    get_filename_component(PROBLEM_ID "${PROBLEM_CMAKE}" DIRECTORY)
    if(NOT PROBLEM_ID MATCHES "^[1-9][0-9]*$")
        continue()
    endif()
    set(source_dir "${CMAKE_CURRENT_SOURCE_DIR}/${PROBLEM_ID}")
    set(binary_dir "${CMAKE_CURRENT_BINARY_DIR}/${PROBLEM_ID}")
    if(EXISTS "${source_dir}/main.cpp")
        # Keep legacy default targets and per-problem configuration unchanged.
        add_subdirectory("${PROBLEM_ID}")
    endif()
    add_problem_variants("${PROBLEM_ID}" "${source_dir}" "${binary_dir}")
endforeach()
