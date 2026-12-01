"""Shared terminal layouts for the workspace commands."""

import subprocess
import sys

from rich import box
from rich.console import Console
from rich.table import Table
from rich.text import Text
from rich.theme import Theme

THEME = Theme({"accent": "bold cyan", "muted": "dim", "ready": "green", "missing": "yellow"})
console = Console(theme=THEME, highlight=False, markup=False)


def clean(text):
    return "".join(character if character.isprintable() else " " for character in str(text))


def heading(title, description=""):
    console.print()
    console.print(Text("  " + clean(title), style="accent"))
    if description:
        console.print(Text("  " + clean(description), style="muted"))
    console.print()


def table(headers, rows):
    rows = [tuple(clean(value) for value in row) for row in rows]
    if console.width < 40:
        for row in rows:
            for label, value in zip(headers, row):
                console.print(Text(f"  {label}: {value}"))
            console.print()
        return
    layout = Table(box=box.SIMPLE_HEAD, show_edge=False, padding=(0, 1),
                   header_style="muted", pad_edge=False)
    for header in headers:
        layout.add_column(header, justify="right" if header == "ID" else "left",
                          no_wrap=header in {"ID", "Status"}, overflow="fold")
    for row in rows:
        layout.add_row(*(Text(value, style=value if value in {"ready", "missing"} else "", overflow="fold")
                         for value in row))
    console.print(layout)
    console.print()


def help_screen():
    heading("CSES workspace", "Pick a problem. Build and test only what you are working on.")
    sys.stdout.flush()
    result = subprocess.run(["just", "--list", "--list-heading", "", "--list-prefix", "  "])
    console.print("\n  Start here: just init\n  Local settings: just setup\n")
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(help_screen())
