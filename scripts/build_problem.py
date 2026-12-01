"""Shared CMake build operations for the Just recipes."""

import argparse
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys

from variants import available_variants, resolve_solution, selected_variant

ROOT = Path(__file__).resolve().parents[1]


def generator_backend():
    generator = os.environ.get("CMAKE_GENERATOR") or ("Ninja" if os.name == "nt" else "Unix Makefiles")
    backends = {"Ninja": "ninja", "Unix Makefiles": "make",
                "MinGW Makefiles": "mingw32-make", "MSYS Makefiles": "make"}
    if generator not in backends:
        raise ValueError("Choose a single-configuration GCC generator: Ninja, Unix Makefiles, "
                         "MinGW Makefiles, or MSYS Makefiles.")
    return generator, backends[generator]


def configure(root, force=False):
    build = root / "build"
    stamp = build / ".configured"
    if not force and stamp.is_file() and (build / "CMakeCache.txt").is_file():
        inputs = [root / "CMakeLists.txt", root / "problems"]
        for pattern in ("problems/CMakeLists.txt", "problems/[0-9]*/",
                        "problems/*/CMakeLists.txt", "cmake/*.cmake"):
            inputs.extend(root.glob(pattern))
        if all(path.stat().st_mtime_ns <= stamp.stat().st_mtime_ns for path in inputs):
            return
    command = ["cmake", "-S", ".", "-B", "build"]
    if os.name == "nt" and not (build / "CMakeCache.txt").is_file() and not os.environ.get("CMAKE_GENERATOR"):
        command += ["-G", "Ninja"]
    subprocess.run(command, cwd=root, check=True)
    stamp.touch()


def build_solution(root, solution=None, *, test=False, cases=""):
    configure(root)
    command = ["cmake", "--build", "build", "--parallel", os.environ.get("CSES_JOBS", "2")]
    if solution is not None:
        command += ["--target", solution.test_target if test else solution.target]
        print(f"Solution: {solution.problem_id}/{solution.name} ({solution.source.relative_to(root)})",
              file=sys.stderr, flush=True)
    env = os.environ.copy()
    if test:
        env["CSES_TEST_CASES"] = cases
    print(shlex.join(command), flush=True)
    subprocess.run(command, cwd=root, env=env, check=True)


def problem_ids(root):
    return sorted(folder.name for folder in (root / "problems").iterdir()
                  if re.fullmatch(r"[1-9][0-9]*", folder.name)
                  and folder.is_dir() and available_variants(folder))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("build").add_argument("id", nargs="?", default="")
    test = actions.add_parser("test")
    test.add_argument("id")
    test.add_argument("cases", nargs="?", default="")
    for name in ("test-all", "configure", "list", "clean", "distclean"):
        actions.add_parser(name)
    args = parser.parse_args()
    try:
        if args.action in {"build", "test", "test-all"}:
            variant = selected_variant()
            if args.action == "test-all":
                for problem_id in problem_ids(ROOT):
                    build_solution(ROOT, resolve_solution(ROOT, problem_id, variant), test=True)
            elif args.id:
                build_solution(ROOT, resolve_solution(ROOT, args.id, variant),
                               test=args.action == "test", cases=getattr(args, "cases", ""))
            elif variant or args.action == "test":
                raise ValueError("Provide a problem ID.")
            else:
                build_solution(ROOT)
        elif args.action == "configure":
            configure(ROOT, force=True)
        elif args.action == "list":
            for problem_id in problem_ids(ROOT):
                print(problem_id)
        elif args.action == "clean":
            if (ROOT / "build/CMakeCache.txt").is_file():
                subprocess.run(["cmake", "--build", "build", "--target", "clean"], cwd=ROOT, check=True)
            for output in (ROOT / "build").rglob("actual_*.txt"):
                output.unlink()
        elif (ROOT / "build").exists():
            shutil.rmtree(ROOT / "build")
        return 0
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
