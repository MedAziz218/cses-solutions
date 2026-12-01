# CSES Problem Set

My C++ solutions to the [CSES Problem Set](https://cses.fi/problemset/), added
incrementally. Solutions and statements are committed; official test cases stay local.

## Layout

```text
problems/
├── CMakeLists.txt          # Automatic problem discovery
├── 1068/
│   ├── main.cpp            # Default solution
│   ├── rows.cpp            # Optional standalone variant, with its own main()
│   ├── statement.md        # Problem statement, limits, and examples
│   ├── CMakeLists.txt
│   ├── in/                 # Local test inputs (*.txt), ignored by Git
│   └── out/                # Local expected outputs (*.out), ignored by Git
└── ...
scripts/
├── add_problem.py          # Creates a starter or restores tests only
├── build_problem.py        # Shared incremental CMake commands
├── init.py                 # Fresh-clone setup
├── cses_config.py          # Local credential loading
├── open_problem.py         # Configurable editor shortcut
├── run_problem.py          # Stdin or selected test inputs
├── variants.py             # Create, list, and resolve named solutions
└── submit.py               # Confirmed C++17 submission
tests/
├── __init__.py             # Test discovery setup
├── helpers.py              # Portable executable fixtures
├── test_just.py            # Shell-free recipe and argument checks
├── test_open.py            # Editor shortcut checks
├── test_run.py             # Stdin and test-file run checks
├── test_submit.py          # Submission checks (mocked uploads)
├── test_tooling.py         # Other offline regression checks
└── test_variants.py        # Variant selection and build integration
cmake/
├── problem_variants.cmake  # Automatic named targets
└── test_runner.cmake       # Shared test runner
CMakeLists.txt
justfile
```

Build artifacts and downloaded tests are ignored by Git. Solutions, statements,
and per-problem CMake files are tracked under `problems/`. To commit one problem,
stage only its folder, e.g. `git add problems/1069`; no shared registration file
needs staging, even when other problems are pending.

## Shortcuts

Run these from the project root. Just is the command interface; CMake handles
incremental builds. Use `just --list` to browse commands by group. To generate
shell completions, run `just --completions bash` (or `zsh` or `fish`).
Use `just jobs=4 build` to change build parallelism.

| Action | Command |
| --- | --- |
| Initialize after cloning | `just init` |
| Restore one test set | `just download-tests 1068` |
| Build all | `just` |
| Build one | `just build 1070` |
| Build and test one | `just test 1070` |
| Run one test case | `just test 1068 3` |
| Run selected cases | `just test 1068 1,3,7` |
| Test all | `just test-all` |
| Check tooling | `just check` |
| Build and run (stdin) | `just run 1070` |
| Run with test input | `just run 1069 2` |
| Run multiple inputs | `just run 1069 2,3,5-9` |
| Open solution | `just open 1069` |
| Submit after local tests | `just submit 1068` |
| Add problem | `just add 1071` |
| Add named variant | `just add-variant 1072 rows` |
| List variants | `just list-variants 1072` |
| Set the default | `just set-main 1072 rows` |
| List problems | `just list` |
| Remove compiled outputs | `just clean` |
| Remove entire build directory | `just distclean` |
| Help | `just help` |

Case names match input filenames: `3` selects `in/3.txt`, while `01` selects
`in/01.txt`. A `.txt` suffix is optional. Unknown cases fail with an error;
omitting the selection runs all cases. Selection applies only to that invocation.

`just run 1069` reads from stdin as usual. `just run 1069 2` instead reads
`problems/1069/in/2.txt` and prints the program's output without comparing it.
Lists (`2,3`), inclusive ranges (`2-9`), and combinations (`2,3,5-9`) are supported.
The command builds once, runs inputs in the selected order, removes duplicates,
and labels output when multiple inputs are selected. A program failure stops the
remaining runs. All input paths are checked before building or running.

Use `just test 1069 2` to compare against the expected output. For zero-padded
filenames, pass the exact name: `just run 1069 02` selects `in/02.txt`;
`02-09` selects zero-padded names. Descending ranges and missing/invalid cases
are rejected. Range selection currently applies to `run`; `test` accepts names
or comma-separated lists.

Explicit redirection still works: `just run 1070 < problems/1070/in/1.txt`.
Builds are incremental: configuration runs automatically for a fresh build or
when CMake definitions or the set of problem/variant files changes. Sources and
headers use CMake's dependency tracking. An unchanged `run` checks the target but
does not reconfigure, compile, or link. Use `just configure` when you explicitly
want to force configuration.
Building does not run tests. Test commands fail until your solution produces the
expected output. Clean commands leave your sources and downloaded tests intact.

## Multiple solutions to one problem

Keep the source layout flat: `main.cpp` and named, independently submittable
programs sit together in the problem folder. Every other validly named `.cpp`
file at that level is a variant. Helper files can go in a separate subfolder;
they are not discovered as standalone solutions.

```bash
just add-variant 1072 rows       # Empty starter, not a copy of main.cpp
just list-variants 1072
```

This creates `problems/1072/rows.cpp` using the same starter template.
It never overwrites existing files, needs no login, and changes no shared or
per-problem CMake files. Names must start with a letter and contain only letters,
digits, underscores, or hyphens. `main` is reserved for the default `main.cpp`.

Choose a variant with a Just variable before the recipe. `v` is the short alias
for `variant`:

```bash
just build 1072                         # main.cpp
just variant=rows build 1072
just v=rows run 1072                    # Named solution, stdin
just v=rows run 1072 2-9                # Named solution, selected inputs
just v=rows test 1072 1,3
just v=rows open 1072                   # Opens rows.cpp
just v=rows open 1072 vim
just v=rows submit 1072                 # Tests and confirms this exact source
```

Default and error behavior is deliberate:

- No selector uses the saved default, falling back to `main.cpp` only when no
  default setting exists. Adding variants alone does not change the default.
- Explicit `variant=main` / `v=main` always selects the actual `main.cpp`.
- Without a saved default or `main.cpp`, commands error and list available
  variants—even if there is only one. Select a name or save a default.
- If the saved default's source is deleted, commands error instead of silently
  switching to `main.cpp`.
- Unknown names never fall back to another source.
- Conflicting `variant` and `v` values are errors; matching values are allowed.

### Change the default without touching source files

```bash
just set-main 1072 rows
just run 1072                 # Now uses rows.cpp
just v=main run 1072          # Still explicitly uses main.cpp
just set-main 1072 main       # Restore main.cpp as the default
```

`set-main` validates that the source exists and atomically adds/updates one
setting in that problem's `CMakeLists.txt`:

```cmake
set(CSES_DEFAULT_VARIANT "rows")
```

Nothing is copied, renamed, deleted, or backed up. `main.cpp` stays intact.
The saved choice applies consistently to build, run, test, open, and submit;
explicit `variant=` / `v=` overrides it for one command. `list-variants` marks
the saved default. Changing to the already-selected default is a no-op.
There is no prompt because no source is overwritten, and no automatic staging
or committing. The per-problem setting can be committed with that solution.

This is the workspace-command default. Direct CMake targets remain explicit:
`problem_<id>` builds `main.cpp`, while `problem_<id>__<name>` builds the named
variant. Prefer the Just commands to honor the saved default automatically.

Each variant has its own executable and test-result files. Test inputs, expected
outputs, statement, and write-up remain shared. Build/test messages identify the
selected source. Submission confirmation shows its name, full path, and hash;
the uploaded bytes are the same bytes that were tested.

`just` without an ID builds all default and named solutions. `test-all`
checks each problem's default, not every variant. A selector applies to every
problem in `test-all`; a missing matching variant is an error rather than a
silent fallback. Fresh-clone initialization also finds variant-only problems.

The test runner still compares whitespace-normalized output to expected files.
For constructive problems that allow different valid outputs, testing arbitrary
variants correctly requires a problem-specific validity checker; selecting a
variant does not change that limitation.

## Open a solution

```bash
just open 1069                  # Open problems/1069/main.cpp
just open 1069 vim              # One-off override
just open 1069 'code --wait'    # Editor arguments are supported
```

Set a persistent local default in `.env`:

```dotenv
CSES_EDITOR=vim
```

Selection order: explicit override, process `CSES_EDITOR`, `.env`'s
`CSES_EDITOR`, `VISUAL`, `EDITOR`, then `code`. Quoted executable paths and
arguments are supported, but shell expressions/pipelines are not evaluated.
The editor runs in the foreground, so terminal editors such as Vim work normally.
Missing problems are reported, not automatically created; no build/login is needed.

## Setup after cloning

Prerequisites: `just`, Python 3.9+, CMake 3.16+, a C++17 compiler available as
`c++`, and the backend for your CMake generator (typically GNU Make or Ninja).
There is no project Makefile and there are no Python packages to install.
Recipes use `python3` on Linux/macOS and `python` on Windows. On Windows, `python`
must run Python 3.9 or later. Just launches Python directly, so recipes do not
require Bash, `sh`, or PowerShell. See [Windows setup](#windows-setup) for the
native compiler setup.

An optional local `.env` avoids repeated credential prompts:

```bash
cp .env.example .env
chmod 600 .env
# Edit .env and fill in CSES_USERNAME and CSES_PASSWORD.
```

`.env` contains plaintext secrets: it is Git-ignored and must never be shared.
Only the blank `.env.example` belongs in Git. Values are literal (no variable or
shell expansion); single/double quotes are optional. Credential precedence is
command-line arguments, process environment, `.env`, then interactive prompts.
You can omit the password from `.env` to keep using the hidden password prompt.

```bash
just init
just
```

You can also run `just init` without a username; it prompts only
when tests are missing. Initialization checks for build tools, restores missing
test sets for existing problems, and configures `build/`. It does not compile or
run solutions. Credentials come from environment/`.env` or a hidden password
prompt. The scripts never write credentials or login cookies to disk.

Repeated initialization skips test sets whose input/output files are already
paired. It never changes solution, statement, or CMake source files, and refuses
to overwrite differing local tests. Interrupted downloads can be retried. A
repository with no problems needs no login.

For offline build setup without downloading tests, use `just configure`. A test command fails with setup instructions if its tests are
missing rather than silently passing.

The repository can start with no problems. Add one using `just add ID USERNAME`
or the script below, then implement its `main.cpp`.

To restore tests for just one existing problem:

```bash
just download-tests 1068 YOUR_USERNAME
# Or: python3 scripts/add_problem.py 1068 YOUR_USERNAME --tests-only
```

### Windows setup

Run the commands in PowerShell or Command Prompt. WSL and Git Bash are not
required.

1. Install Just, Python, CMake, and Ninja. For example, with WinGet:

   ```powershell
   winget install --id Casey.Just -e
   winget install --id Python.Python.3.13 -e
   winget install --id Kitware.CMake -e
   winget install --id Ninja-build.Ninja -e
   ```

2. Download and extract the x64 release of
   [w64devkit](https://github.com/skeeto/w64devkit/releases). Add its `bin`
   directory to your user `PATH`. This provides GCC, including `c++`. The
   solutions use GCC headers such as `bits/stdc++.h`; MSVC is not supported.

3. Open a new terminal. Ensure `just`, `python`, `cmake`, `ninja`, and `c++` are
   on `PATH`. Select the single-configuration Ninja generator. In PowerShell:

   ```powershell
   $env:CMAKE_GENERATOR = "Ninja"
   just configure
   just build 1068
   just check
   ```

   In Command Prompt, use `set CMAKE_GENERATOR=Ninja` instead. Set the generator
   in each new terminal, or save `CMAKE_GENERATOR=Ninja` as a user environment
   variable. If `build/` was configured with another generator or operating
   system, run `just distclean` before configuring again.

4. To restore official tests, optionally copy `.env.example` with
   `Copy-Item .env.example .env`, edit your credentials, and run `just init`.
   Restrict access to `.env` through Windows file permissions. Do not commit it.

The shortcuts and variant selectors above work unchanged. For stdin in
PowerShell, use a pipeline instead of `<` redirection:

```powershell
Get-Content problems/1068/in/1.txt | just run 1068
# Or let the recipe open the input directly:
just run 1068 1
```

## Run tests for a problem

```bash
just test 1068          # All cases (after adding the problem)
just test 1068 1,3      # Selected cases
```

## Submit a solution

```bash
just submit 1068
```

Currently supports C++17, using `main.cpp` by default or a selected named
solution (`just v=rows submit 1072`). The command runs **all** local tests for
that implementation, ignoring any case selection. Failed or missing tests stop
submission. It then shows the variant, source path, and hash and asks:

```text
Submit to CSES? [y/N]
```

Only `y` or `yes` confirms. Enter, any other answer, EOF, or interruption before
upload cancels. There is no confirmation-bypass flag. Login and upload happen
only after confirmation, using environment/`.env` credentials or prompts.

The tool makes one upload attempt, then prints the submission's verdict link;
it does not claim acceptance or repeatedly poll CSES. On an upload timeout or
unclear response, inspect your submission history before trying again—the server
may already have received it. Rate limits and authentication/security failures
stop the command; it does not bypass protections.

This uses CSES's website form, not a documented public submission API. Automation
permission has not been confirmed; use at your own discretion and follow any
site rules or restrictions. Manual submission remains an option.

## Check the tooling

Run the offline checks for statement formatting, starter compilation, problem
creation, overwrite protection, and test-case selection:

```bash
just check
# Direct: python3 -m unittest discover -s tests -t . -p 'test_*.py' -v
```

These checks use temporary fixtures and do not log in or download anything.

## Adding test cases

Place input files in `problems/<id>/in/` and expected output in `problems/<id>/out/`:

```
problems/1068/
├── in/
│   ├── 01.txt    # input for test 1
│   └── 02.txt    # input for test 2
└── out/
    ├── 01.out    # expected output for test 1
    └── 02.out    # expected output for test 2
```

## Add a problem

Requires Python 3, with no extra packages. From the project root:

```bash
python3 scripts/add_problem.py 1070
# Uses environment/.env credentials, or prompts for missing values.
```

Alternatively, supply all three arguments (the password may appear in shell history
and process listings):

```bash
python3 scripts/add_problem.py 1070 YOUR_USERNAME 'YOUR_PASSWORD'
```

The script logs in, downloads official tests, saves the problem description as
`problems/1070/statement.md`, creates `problems/1070/main.cpp` with no solution,
without editing any shared CMake files. Numeric folders with a `CMakeLists.txt`
and a default or named C++ solution are discovered automatically. Existing problem
folders are never overwritten. The scripts never write credentials or login
cookies to disk; an optional `.env` is created and maintained by you.
The script works from any directory; run the following commands from this project's root:

```bash
cmake -S . -B build
cmake --build build --target problem_1070  # Build only
cmake --build build --target test_1070     # Build and run tests
```

Tests run only when you request a `test_NNNN` target. The empty starter will fail
output checks until you implement your solution.

## Commit messages

Use `<type>(<scope>): <summary>`. Keep problem changes separate from tooling:

```text
solve(1068): implement weird algorithm
fix(1068): use 64-bit integers to prevent overflow
chore(1070): add starter and problem statement
feat(tooling): restore missing tests after cloning
fix(tooling): preserve local test files
docs(repo): document local setup
```

Problem scopes are their CSES IDs; infrastructure uses `tooling`, and
repository-wide documentation/policy uses `repo`. See [AGENTS.md](AGENTS.md) for
the full conventions and pre-commit checks. These are documented rules, not an
automated Git hook.
