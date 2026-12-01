#!/usr/bin/env python3
"""Browse local problem titles, default solutions, and test availability."""

import argparse
from pathlib import Path
import sys

from add_problem import has_tests
from build_problem import problem_ids
from cli_ui import heading, table
from variants import available_variants, default_variant

ROOT = Path(__file__).resolve().parents[1]


def problem_row(root, problem_id):
    folder = root / "problems" / problem_id
    title = "Untitled problem"
    statement = folder / "statement.md"
    if statement.is_file():
        with statement.open(encoding="utf-8-sig") as source:
            for line in source:
                if line.startswith("# "):
                    title = line[2:].strip()
                    break
    sources = available_variants(folder)
    try:
        default = default_variant(folder)
        if default == "main" and default not in sources:
            default = "choose variant"
        elif default not in sources:
            default += " (missing)"
    except ValueError:
        default = "invalid default"
    count = len(list((folder / "in").glob("*.txt")))
    if has_tests(folder):
        tests = f"{count} case" + ("s" if count != 1 else "")
    else:
        tests = "missing / incomplete" if count else "not downloaded"
    return problem_id, title, default, tests


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plain", action="store_true", help="print only IDs, one per line")
    args = parser.parse_args()
    try:
        ids = problem_ids(ROOT)
        if args.plain:
            print("\n".join(ids), end="\n" if ids else "")
            return 0
        heading("CSES / problems", f"{len(ids)} local problems. Test availability is not a submission verdict.")
        if ids:
            table(("ID", "Problem", "Default", "Local tests"),
                  [problem_row(ROOT, problem_id) for problem_id in ids])
            print("  just open ID     just run ID     just test ID\n")
        else:
            print("  No problems yet. Start with just add ID.\n")
        print("  New problem: just add ID")
        print("  Missing tests: just download-tests ID\n")
        return 0
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
