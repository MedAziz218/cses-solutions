set shell := ["uv", "run", "--locked", "python", "-c"]
set windows-shell := ["uv", "run", "--locked", "python", "-c"]
set positional-arguments

variant := ""
v := ""
jobs := "2"
export CSES_VARIANT := variant
export CSES_V := v
export CSES_JOBS := jobs

# Show help without building or downloading problems.
[private]
default: help

# Show available commands.
help:
    @import subprocess, sys; sys.exit(subprocess.call([sys.executable, "scripts/cli_ui.py"]))

# Build all solutions, or one: just v=rows build 1072
[group('solutions')]
build id="":
    @import subprocess, sys; sys.exit(subprocess.call([sys.executable, "scripts/build_problem.py", "build", *sys.argv[2:]]))

# Test all cases, or a comma-separated list: just test 1068 1,3
[group('solutions')]
test id cases="":
    @import subprocess, sys; sys.exit(subprocess.call([sys.executable, "scripts/build_problem.py", "test", *sys.argv[2:]]))

# Test the default solution for every problem.
[group('solutions')]
test-all:
    @import subprocess, sys; sys.exit(subprocess.call([sys.executable, "scripts/build_problem.py", "test-all"]))

# Run with stdin or selected inputs: just run 1069 2,3,5-9
[group('solutions')]
run id cases="":
    @import subprocess, sys; sys.exit(subprocess.call([sys.executable, "scripts/run_problem.py", *sys.argv[2:]]))

# Open the selected source, optionally using a different editor.
[group('solutions')]
open id editor="":
    @import subprocess, sys; sys.exit(subprocess.call([sys.executable, "scripts/open_problem.py", sys.argv[2], "--editor=" + sys.argv[3]]))

# Test and submit only after confirmation (default: no).
[group('solutions')]
submit id username="":
    @import subprocess, sys; sys.exit(subprocess.call([sys.executable, "scripts/submit.py", *sys.argv[2:]]))

# Download a problem, tests, and a starter.
[group('problems')]
add id username="":
    @import subprocess, sys; sys.exit(subprocess.call([sys.executable, "scripts/add_problem.py", *sys.argv[2:]]))

# Restore missing tests for all problems after confirmation, or specify an ID.
[group('problems')]
download-tests id="--all" username="":
    @import subprocess, sys; sys.exit(subprocess.call([sys.executable, "scripts/download_tests.py", sys.argv[2], "--username=" + sys.argv[3]]))

# Create a named standalone starter.
[group('problems')]
add-variant id name:
    @import subprocess, sys; sys.exit(subprocess.call([sys.executable, "scripts/variants.py", "add", *sys.argv[2:]]))

# List variants and mark the saved default.
[group('problems')]
list-variants id:
    @import subprocess, sys; sys.exit(subprocess.call([sys.executable, "scripts/variants.py", "list", *sys.argv[2:]]))

# Save the default variant without modifying sources.
[group('problems')]
set-main id name:
    @import subprocess, sys; sys.exit(subprocess.call([sys.executable, "scripts/variants.py", "set-main", *sys.argv[2:]]))

# Browse titles, default variants, and tests (or: just list --plain).
[group('problems')]
list options="":
    @import subprocess, sys; sys.exit(subprocess.call([sys.executable, "scripts/list_problems.py", *filter(None, sys.argv[2:])]))

# Prepare the uv environment and check tools; no problem downloads or builds.
[group('maintenance')]
init:
    @import subprocess, sys; sys.exit(subprocess.call([sys.executable, "scripts/init.py"]))

# Set credentials and an editor interactively in .env.local.
[group('maintenance')]
setup:
    @import subprocess, sys; sys.exit(subprocess.call([sys.executable, "scripts/setup_env.py"]))

# Run offline tooling tests.
[group('maintenance')]
check:
    @import subprocess, sys; sys.exit(subprocess.call([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", ".", "-v"]))

# Force CMake configuration without building.
[group('maintenance')]
configure:
    @import subprocess, sys; sys.exit(subprocess.call([sys.executable, "scripts/build_problem.py", "configure"]))

# Remove compiled outputs and test results.
[group('maintenance')]
clean:
    @import subprocess, sys; sys.exit(subprocess.call([sys.executable, "scripts/build_problem.py", "clean"]))

# Remove the entire build directory.
[group('maintenance')]
distclean:
    @import subprocess, sys; sys.exit(subprocess.call([sys.executable, "scripts/build_problem.py", "distclean"]))
