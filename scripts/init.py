#!/usr/bin/env python3
"""Check build tools after uv prepares the local Python environment."""

import argparse
import os
from pathlib import Path
import shutil
import sys

from build_problem import generator_backend
from cli_ui import heading, table


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    heading("CSES / setup check", "Python environment ready. No CSES downloads, CMake configuration, or builds.")
    rows = [("Python 3.13", "ready" if sys.version_info[:2] == (3, 13) else "missing", sys.executable)]
    try:
        generator, backend = generator_backend()
    except ValueError as exc:
        print(f"  {exc}", file=sys.stderr)
        return 1
    for label, executable in (("uv", "uv"), ("CMake", "cmake"), ("C++17 compiler", "c++"), (generator, backend)):
        path = shutil.which(executable)
        location = path or f"Install {executable} and add it to PATH"
        if path and len(path) > 48:
            location = "..." + os.sep + str(Path(*Path(path).parts[-3:]))
        rows.append((label, "ready" if path else "missing", location))
    table(("Tool", "Status", "Location / action"), rows)
    if any(status != "ready" for _, status, _ in rows):
        print("  Install the missing tools, then run just init again.\n", file=sys.stderr)
        return 1
    print("  Ready. Choose your next step:\n")
    print("    just setup                 Set local credentials and editor")
    print("    just add ID                Start a new problem")
    print("    just list                  Browse existing problems")
    print("    just download-tests ID     Restore tests for one problem")
    print("    just build ID              Build one problem\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
