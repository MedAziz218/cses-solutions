#!/usr/bin/env python3
"""Interactively save optional credentials and an editor in .env.local."""

import argparse
import getpass
import os
from pathlib import Path
import sys
import tempfile
import warnings

from cli_ui import clean, heading, table
from cses_config import KEYS, read_dotenv

ROOT = Path(__file__).resolve().parents[1]
FIELD_ORDER = ("CSES_USERNAME", "CSES_PASSWORD", "CSES_EDITOR")


def settings_text(path, values):
    for key, value in values.items():
        if any(not character.isprintable() for character in value):
            raise ValueError(f"{key} must be a single printable line.")
    lines = path.read_text(encoding="utf-8-sig").splitlines() if path.exists() else []
    output = []
    remaining = dict(values)
    for line in lines:
        key = line.strip().removeprefix("export ").partition("=")[0].strip()
        if key in KEYS:
            if key in remaining:
                output.append(f'{key}="{remaining.pop(key)}"')
        else:
            output.append(line)
    for key in FIELD_ORDER:
        if key in remaining:
            output.append(f'{key}="{remaining[key]}"')
    return "\n".join(output) + "\n"


def save_settings(path, content):
    descriptor, name = tempfile.mkstemp(prefix=".env.local-", dir=path.parent)
    temporary = Path(name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as output:
            output.write(content)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    if not sys.stdin.isatty():
        print("Run just setup in an interactive terminal. No files changed.", file=sys.stderr)
        return 1
    heading("CSES / local settings", "Saved only in this checkout's Git-ignored .env.local.")
    print("  Enter keeps the current value. Type - to clear it.")
    print("  Password input is hidden. A blank password prompts at login.")
    print("  Saved passwords are plaintext. Ctrl+C cancels without saving.\n")
    try:
        current = read_dotenv(ROOT)
        values = {}
        username = input(f"  Username [{clean(current.get('CSES_USERNAME') or 'not set')}]: ").strip()
        values["CSES_USERNAME"] = "" if username == "-" else username or current.get("CSES_USERNAME", "")
        saved = "saved; Enter keeps it" if current.get("CSES_PASSWORD") else "optional"
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            password = getpass.getpass(f"  Password [{saved}]: ")
        values["CSES_PASSWORD"] = "" if password == "-" else password or current.get("CSES_PASSWORD", "")
        editor = input(f"  Editor [{clean(current.get('CSES_EDITOR') or 'code')}]: ").strip()
        values["CSES_EDITOR"] = "" if editor == "-" else editor or current.get("CSES_EDITOR", "")
        path = ROOT / ".env.local"
        content = settings_text(path, values)
        print()
        table(("Setting", "After save"), [
            ("Username", values["CSES_USERNAME"] or "prompt at login"),
            ("Password", "saved (hidden)" if values["CSES_PASSWORD"] else "prompt at login"),
            ("Editor", values["CSES_EDITOR"] or "VISUAL / EDITOR / code"),
        ])
        if input("  Save .env.local? [y/N] ").strip().lower() not in {"y", "yes"}:
            print("\n  Cancelled. No files changed.\n")
            return 0
        save_settings(path, content)
        print("\n  Saved .env.local. Process environment variables still take priority.")
        print("  Keep this file private. Never commit it.\n")
        return 0
    except (EOFError, KeyboardInterrupt):
        print("\n  Cancelled. No files changed.\n")
        return 0
    except getpass.GetPassWarning:
        print("Cannot hide password input. No files changed.", file=sys.stderr)
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
