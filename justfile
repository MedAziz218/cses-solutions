set positional-arguments

variant := ""
v := ""
jobs := "2"
export CSES_VARIANT := variant
export CSES_V := v
export CSES_JOBS := jobs

# Build all solutions when no recipe is specified.
[private]
default: build

# Show available commands.
help:
    @just --list

# Build all solutions, or one: just v=rows build 1072
[group('solutions')]
build id="":
    @python3 scripts/build_problem.py build "$1"

# Test all cases, or a comma-separated list: just test 1068 1,3
[group('solutions')]
test id cases="":
    @python3 scripts/build_problem.py test "$1" "$2"

# Test the default solution for every problem.
[group('solutions')]
test-all:
    @python3 scripts/build_problem.py test-all

# Run with stdin or selected inputs: just run 1069 2,3,5-9
[group('solutions')]
run id cases="":
    @python3 scripts/run_problem.py "$1" "$2"

# Open the selected source, optionally using a different editor.
[group('solutions')]
open id editor="":
    @python3 scripts/open_problem.py "$1" --editor="$2"

# Test and submit only after confirmation (default: no).
[group('solutions')]
submit id username="":
    @python3 scripts/submit.py "$1" "$2"

# Download a problem, tests, and a starter.
[group('problems')]
add id username="":
    @python3 scripts/add_problem.py "$1" "$2"

# Restore tests for an existing problem.
[group('problems')]
download-tests id username="":
    @python3 scripts/add_problem.py "$1" "$2" --tests-only

# Create a named standalone starter.
[group('problems')]
add-variant id name:
    @python3 scripts/variants.py add "$1" "$2"

# List variants and mark the saved default.
[group('problems')]
list-variants id:
    @python3 scripts/variants.py list "$1"

# Save the default variant without modifying sources.
[group('problems')]
set-main id name:
    @python3 scripts/variants.py set-main "$1" "$2"

# List available problem IDs.
[group('problems')]
list:
    @python3 scripts/build_problem.py list

# Restore missing tests and configure a fresh checkout.
[group('maintenance')]
init username="":
    @python3 scripts/init.py "$1"

# Run offline tooling tests.
[group('maintenance')]
check:
    @python3 -m unittest discover -s tests -t . -v

# Force CMake configuration without building.
[group('maintenance')]
configure:
    @python3 scripts/build_problem.py configure

# Remove compiled outputs and test results.
[group('maintenance')]
clean:
    @python3 scripts/build_problem.py clean

# Remove the entire build directory.
[group('maintenance')]
distclean:
    @python3 scripts/build_problem.py distclean
