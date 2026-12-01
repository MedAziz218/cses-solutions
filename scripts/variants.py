#!/usr/bin/env python3
"""Create, list, and resolve standalone C++ solution variants."""

import argparse
from dataclasses import dataclass
from pathlib import Path
import os
import re
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
NAME_PATTERN = r"[A-Za-z][A-Za-z0-9_-]*"
DEFAULT_PATTERN = re.compile(
    r'^[ \t]*set\([ \t]*CSES_DEFAULT_VARIANT[ \t]+'
    r'(?:"(?P<quoted>[A-Za-z][A-Za-z0-9_-]*)"|(?P<plain>[A-Za-z][A-Za-z0-9_-]*))'
    r'[ \t]*\)[ \t]*(?:#[^\n]*)?$', re.MULTILINE,
)


def selected_variant(explicit=""):
    if explicit:
        return explicit
    long = os.environ.get("CSES_VARIANT", "").strip()
    short = os.environ.get("CSES_V", "").strip()
    if long and short and long != short:
        raise ValueError("variant and v disagree; use one selector or matching values.")
    return long or short


def problem_folder(root, problem_id):
    if not re.fullmatch(r"[1-9][0-9]*", problem_id):
        raise ValueError("problem_id must be a positive integer")
    folder = Path(root) / "problems" / problem_id
    if not folder.is_dir():
        raise ValueError(f"Problem not found: {folder}. Add it first with just add {problem_id}.")
    return folder


def available_variants(folder):
    sources = {}
    if (folder / "main.cpp").is_file():
        sources["main"] = folder / "main.cpp"
    for source in sorted(folder.glob("*.cpp")):
        if source.is_file() and source.stem != "main" and re.fullmatch(NAME_PATTERN, source.stem):
            sources[source.stem] = source
    return sources


@dataclass(frozen=True)
class Solution:
    root: Path
    problem_id: str
    name: str
    source: Path

    @property
    def suffix(self):
        return "" if self.name == "main" else "__" + self.name

    @property
    def target(self):
        return f"problem_{self.problem_id}{self.suffix}"

    @property
    def test_target(self):
        return f"test_{self.problem_id}{self.suffix}"

    @property
    def binary(self):
        directory = self.root / "build" / "problems" / self.problem_id
        if self.name != "main":
            directory /= "solutions"
        return directory / (self.target + (".exe" if os.name == "nt" else ""))


def default_variant(folder):
    """Read the single-line CMake setting without executing arbitrary CMake code."""
    config = folder / "CMakeLists.txt"
    if not config.is_file():
        return "main"
    text = config.read_text(encoding="utf-8")
    matches = list(DEFAULT_PATTERN.finditer(text))
    setters = re.findall(r"(?m)^[ \t]*set\([ \t]*CSES_DEFAULT_VARIANT\b", text)
    if len(matches) != len(setters) or len(matches) > 1:
        raise ValueError(f"Invalid default setting in {config}; use one line: "
                         'set(CSES_DEFAULT_VARIANT "name")')
    if not matches:
        return "main"
    return matches[0].group("quoted") or matches[0].group("plain")


def set_default_variant(root, problem_id, name):
    """Change only the default-selection metadata; never touch source files."""
    if not re.fullmatch(NAME_PATTERN, name):
        raise ValueError("Invalid variant name.")
    solution = resolve_solution(root, problem_id, name)
    config = solution.source.parent / "CMakeLists.txt"
    if not config.is_file():
        raise ValueError(f"Missing problem CMakeLists.txt: {config}")
    if default_variant(config.parent) == name:
        return solution
    original = config.read_text(encoding="utf-8")
    setting = f'set(CSES_DEFAULT_VARIANT "{name}")'
    match = DEFAULT_PATTERN.search(original)
    if match:
        updated = original[:match.start()] + setting + original[match.end():]
    else:
        updated = setting + "\n\n" + original
    # Replace the configuration atomically; a failed write leaves it intact.
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=config.parent,
                                         prefix=".default-", suffix=".tmp", delete=False) as output:
            temporary = Path(output.name)
            output.write(updated)
        os.chmod(temporary, config.stat().st_mode & 0o777)
        os.replace(temporary, config)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return solution


def resolve_solution(root, problem_id, variant=""):
    folder = problem_folder(root, problem_id)
    name = variant or default_variant(folder)
    if not re.fullmatch(NAME_PATTERN, name):
        raise ValueError("Invalid variant name; use a letter followed by letters, digits, '_' or '-'.")
    sources = available_variants(folder)
    if name not in sources:
        available = ", ".join(sources) or "none"
        if name == "main":
            raise ValueError(f"No main.cpp for {problem_id}. Available variants: {available}. "
                             f"Select one with just v=NAME run {problem_id}, or use set-main to save a default.")
        label = "Default variant" if not variant else "Variant"
        raise ValueError(f"{label} '{name}' not found for {problem_id}. Available variants: {available}.")
    return Solution(Path(root), problem_id, name, sources[name])


def create_variant(root, problem_id, name):
    folder = problem_folder(root, problem_id)
    if name == "main" or not re.fullmatch(NAME_PATTERN, name):
        raise ValueError("Variant name must start with a letter, contain only letters, digits, '_' or '-', "
                         "and cannot be 'main' (reserved for main.cpp).")
    if not (folder / "CMakeLists.txt").is_file():
        raise ValueError(f"Missing problem CMakeLists.txt in {folder}.")
    from add_problem import STARTER
    source = folder / f"{name}.cpp"
    try:
        with source.open("x", encoding="utf-8") as output:
            output.write(STARTER)
    except FileExistsError:
        raise ValueError(f"Refusing to overwrite existing variant: {source}") from None
    return source


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="action", required=True)
    add = subparsers.add_parser("add", help="create an empty named starter")
    add.add_argument("problem_id")
    add.add_argument("name")
    default = subparsers.add_parser("set-main", help="save the default without copying or replacing sources")
    default.add_argument("problem_id")
    default.add_argument("name")
    listing = subparsers.add_parser("list", help="list main and named variants")
    listing.add_argument("problem_id")
    args = parser.parse_args()
    try:
        if args.action == "add":
            print(f"Created {create_variant(ROOT, args.problem_id, args.name)}")
        elif args.action == "set-main":
            solution = set_default_variant(ROOT, args.problem_id, args.name)
            print(f"Default for {args.problem_id}: {solution.name} ({solution.source.relative_to(ROOT)})")
            print("Source files unchanged; only CMake default-selection metadata may have changed.")
        elif args.action == "list":
            folder = problem_folder(ROOT, args.problem_id)
            sources = available_variants(folder)
            if not sources:
                raise ValueError(f"No solutions found for {args.problem_id}.")
            default = default_variant(folder)
            if default not in sources:
                print(f"Default '{default}' is unavailable; select a variant or use set-main.", file=sys.stderr)
            for name, path in sources.items():
                label = " (default)" if name == default else ""
                print(f"{name}{label}: {path.relative_to(ROOT)}")
        return 0
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
