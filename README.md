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
├── download_tests.py       # Explicit single or bulk test restoration
├── init.py                 # Build-tool checks after uv prepares Python
├── cli_ui.py               # Rich terminal layouts
├── list_problems.py        # Titles, defaults, and local test availability
├── setup_env.py            # Interactive .env.local setup
├── cses_config.py          # Local credential loading
├── open_problem.py         # Configurable editor shortcut
├── run_problem.py          # Stdin or selected test inputs
├── test_runner.py          # Bounded test diagnostics and saved outputs
├── variants.py             # Create, list, and resolve named solutions
└── submit.py               # Confirmed C++17 submission
tests/
├── __init__.py             # Test discovery setup
├── helpers.py              # Portable executable fixtures
├── test_just.py            # Shell-free recipe and argument checks
├── test_download_tests.py  # Bulk restoration and local-test preservation
├── test_open.py            # Editor shortcut checks
├── test_run.py             # Stdin and test-file run checks
├── test_setup.py           # Safe local settings setup
├── test_workspace.py       # Initialization and CLI integration
├── test_submit.py          # Submission checks (mocked uploads)
├── test_tooling.py         # Other offline regression checks
├── test_test_runner.py     # Test diagnostics and failure classification
└── test_variants.py        # Variant selection and build integration
cmake/
├── problem_variants.cmake  # Automatic named targets
└── test_runner.cmake       # Compatibility entry point for CMake test targets
CMakeLists.txt
justfile
pyproject.toml              # Python version and tooling dependencies
uv.lock                     # Locked dependency versions
.python-version             # Python 3.13
```

Build artifacts and downloaded tests are ignored by Git. Solutions, statements,
and per-problem CMake files are tracked under `problems/`. To commit one problem,
stage only its folder, e.g. `git add problems/1069`; no shared registration file
needs staging, even when other problems are pending.

## Shortcuts

Run these from the project root. Just is the command interface; CMake handles
incremental builds. Bare `just` shows help, not a build. Use `just --list` to
browse commands by group. Every recipe runs through `uv` using the locked
Python environment; no manual activation is needed. To generate
shell completions, run `just --completions bash` (or `zsh` or `fish`).
Use `just jobs=4 build` to change build parallelism.

| Action | Command |
| --- | --- |
| Prepare tooling after cloning | `just init` |
| Set credentials and editor | `just setup` |
| Restore one test set | `just download-tests 1068` |
| Restore all missing test sets after confirmation | `just download-tests` |
| Build all | `just build` |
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
| Browse problems and local tests | `just list` |
| Print only problem IDs | `just list --plain` |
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

Tests compare tokens, ignoring spaces, tabs, and line endings. Failures show the
first five differing tokens in a colored table with expected/actual line numbers
and total mismatch counts. Narrow terminals use stacked rows; colors are automatic
on terminals and disabled with `NO_COLOR=1`. Reports remain plain text.
For counted inputs with one nonempty row per query and one expected answer per
line, the table also shows the corresponding input row. These are positional
hints, assuming one answer per input row, not a problem-aware mapping. Other input
formats get a bounded preview instead. Extra or missing output, crashes,
10-second timeouts, and missing expected files have separate diagnostics.
Input previews, stderr previews, and individual tokens are bounded.
Full output, stderr, and a diagnostic summary are saved as `actual_<case>.txt`,
`stderr_<case>.txt`, and `report_<case>.txt` under `build/problems/<id>/`, or
`build/problems/<id>/solutions/<variant>/` for named variants. `just clean` removes
these artifacts too. Just builds the selected executable and runs the Python test
runner directly; existing CMake test targets use the same runner.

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

`just build` without an ID builds all default and named solutions. `test-all`
checks each problem's default, not every variant. A selector applies to every
problem in `test-all`; a missing matching variant is an error rather than a
silent fallback. Bare `just` shows help and never builds problems.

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

Run `just setup` to choose an editor, or set it in `.env.local`:

```dotenv
CSES_EDITOR=vim
```

Selection order: explicit override, process `CSES_EDITOR`, `.env.local`, legacy
`.env`, `VISUAL`, `EDITOR`, then `code`. Quoted executable paths and
arguments are supported, but shell expressions/pipelines are not evaluated.
The editor runs in the foreground, so terminal editors such as Vim work normally.
Missing problems are reported, not automatically created; no build/login is needed.

## Setup after cloning

Install `just`, [uv](https://docs.astral.sh/uv/getting-started/installation/),
CMake 3.16+, a GCC-compatible C++17 compiler available as `c++`, and a build
backend such as Ninja or GNU Make. See [Windows setup](#windows-setup) for
native Windows instructions.

```bash
just init
just setup       # Optional credentials and editor
just add 1234   # Download only the new problem and its tests
```

Every recipe uses `uv run --locked`. uv provides Python 3.13, creates `.venv/`,
and installs the dependencies pinned in `uv.lock`, including Rich. You do not
need to install Python separately or activate the environment. The first
command can download Python and packages. Later commands reuse the environment.

`just init` prepares that environment and checks Python, uv, CMake, the compiler,
and the selected build backend. It never logs in to CSES, downloads problem
tests, configures CMake, or compiles solutions. Rerunning it is safe. The first
explicit build configures CMake automatically.

`just setup` asks for a username, an optional hidden password, and an editor.
Enter keeps existing file settings; `-` clears a setting. Review the summary
and confirm before the command writes `.env.local`. Ctrl+C, EOF, or declining
the confirmation leaves settings files unchanged. Existing comments and unrelated keys
in `.env.local` are preserved. The command needs an interactive terminal.

Passwords are saved as plaintext only when you enter or keep one and confirm.
Leave the password blank to use a hidden prompt at login. `.env.local` and legacy
`.env` are Git-ignored. Never share either file. New files have owner-only
permissions on POSIX; on Windows, restrict access with file permissions.
Only the blank `.env.example` belongs in Git.

Credential precedence is explicit arguments, process environment, `.env.local`,
legacy `.env`, then interactive prompts. Values are literal, with no variable
or shell expansion. Empty values in `.env.local` override saved legacy values.
The wizard does not copy process environment variables into the file. It never
changes legacy `.env` or saves login cookies.

Use `just list` to browse problem titles, selected defaults, and local test
availability. This does not claim that a solution passes or was accepted. Use
`just list --plain` for one ID per line in scripts.

Downloads stay explicit:

```bash
just download-tests 1068     # Restore tests for one existing problem
just download-tests          # Restore all missing test sets after confirmation
just build 1068              # Build one problem
just test 1068               # Build and test one problem
```

With no ID, `just download-tests` restores all missing local test sets after
confirmation with `[Y/n]`. Enter confirms; `n` cancels. Explicit `--all` has the
same behavior. Complete sets are skipped, and credentials are requested only
when downloads are needed. It also includes variant-only problem folders.
Restoring tests skips identical files and refuses to overwrite differing local
tests. Interrupted downloads can be retried. A test command fails with download
instructions when its tests are missing rather than silently passing.
`just configure` remains available to configure CMake without compiling.

### Windows setup

Run the commands in PowerShell or Command Prompt. WSL and Git Bash are not
required.

1. Install Just, uv, CMake, and Ninja. For example, with WinGet:

   ```powershell
   winget install --id Casey.Just -e
   winget install --id astral-sh.uv -e
   winget install --id Kitware.CMake -e
   winget install --id Ninja-build.Ninja -e
   ```

2. Download and extract the x64 release of
   [w64devkit](https://github.com/skeeto/w64devkit/releases). Add its `bin`
   directory to your user `PATH`. This provides GCC, including `c++`. The
   solutions use GCC headers such as `bits/stdc++.h`; MSVC is not supported.

3. Open a new terminal. Ensure `just`, `uv`, `cmake`, `ninja`, and `c++` are on
   `PATH`. Python is managed by uv. In PowerShell or Command Prompt:

   ```powershell
   just init
   just setup
   just list
   just build 1068
   ```

   Fresh Windows builds use Ninja unless you set `CMAKE_GENERATOR`. On other
   platforms, CMake's normal default is GNU Make. If `build/` was configured
   with another generator or operating system, run `just distclean` before
   configuring again.

4. To restore official tests for an existing problem, run
   `just download-tests 1068`. Restrict access to `.env.local` through Windows
   file permissions. Do not commit it.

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
only after confirmation, using environment or local-file credentials, or prompts.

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
# Direct: uv run --locked python -m unittest discover -s tests -t . -p 'test_*.py' -v
```

After uv prepares the environment, these checks use temporary fixtures. They
never log in to CSES or download official tests.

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

From the project root:

```bash
uv run --locked python scripts/add_problem.py 1070
# Uses environment or local-file credentials, or prompts for missing values.
```

Alternatively, supply all three arguments (the password may appear in shell history
and process listings):

```bash
uv run --locked python scripts/add_problem.py 1070 YOUR_USERNAME 'YOUR_PASSWORD'
```

The script logs in, downloads official tests, saves the problem description as
`problems/1070/statement.md`, creates `problems/1070/main.cpp` with no solution,
without editing any shared CMake files. Numeric folders with a `CMakeLists.txt`
and a default or named C++ solution are discovered automatically. Existing problem
folders are never overwritten. The scripts never write credentials or login
cookies to disk. Only `just setup` writes local credentials, after confirmation.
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
