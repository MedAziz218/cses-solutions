#!/usr/bin/env python3
"""Restore tests for one existing problem, or all missing local test sets."""

import argparse
import re
import sys
import urllib.error
import zipfile

from add_problem import ROOT, download_tests, has_tests, restore_tests
from build_problem import problem_ids
from cses_config import get_credentials


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("id", nargs="?", help="existing problem ID")
    parser.add_argument("--all", action="store_true", help="restore missing tests for every existing problem")
    parser.add_argument("--username", help="defaults to local credentials or prompt")
    args = parser.parse_args()
    if args.all and args.id:
        parser.error("provide a problem ID or --all, not both")
    args.all = args.all or not args.id
    try:
        ids = problem_ids(ROOT)
        if args.all:
            pending = [problem_id for problem_id in ids if not has_tests(ROOT / "problems" / problem_id)]
            print(f"Skipped {len(ids) - len(pending)} complete local test sets.")
        else:
            if not re.fullmatch(r"[1-9][0-9]*", args.id) or args.id not in ids:
                parser.error("id must identify an existing problem")
            pending = [args.id]
        if not pending:
            print("No missing test sets. Nothing to download.")
            return 0
        if args.all:
            answer = input(f"Download missing tests for {len(pending)} problems? [Y/n] ").strip().lower()
            if answer not in {"", "y", "yes"}:
                print("Cancelled. Nothing downloaded.")
                return 0
        username, password = get_credentials(args.username, root=ROOT)
        for index, problem_id in enumerate(pending, 1):
            print(f"[{index}/{len(pending)}] Downloading tests for {problem_id}...", flush=True)
            destination = ROOT / "problems" / problem_id
            count = restore_tests(destination, download_tests(problem_id, username, password))
            print(f"Restored {count} tests for {problem_id}; sources unchanged.")
        return 0
    except (OSError, ValueError, zipfile.BadZipFile, urllib.error.URLError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
    except (KeyboardInterrupt, EOFError):
        print("\nCancelled.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
