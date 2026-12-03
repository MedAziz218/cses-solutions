"""Run local cases with bounded diagnostics and saved full outputs."""

import argparse
from itertools import zip_longest
import os
from pathlib import Path
import re
import subprocess
import sys

PREVIEW_LIMIT = 5
TOKEN_LIMIT = 80
STDERR_LIMIT = 2000


def select_inputs(test_dir, cases):
    if not cases:
        inputs = sorted((test_dir / "in").glob("*.txt"))
        if not inputs:
            raise ValueError(f"No test inputs found in {test_dir / 'in'}. "
                             "Run just download-tests ID to restore tests for this problem.")
        return inputs
    inputs = []
    for case in cases.split(","):
        case = case.strip()
        if not re.fullmatch(r"[0-9]+(?:\.txt)?", case):
            raise ValueError(f"Invalid test case '{case}'; use names like 1 or 01, separated by commas.")
        path = test_dir / "in" / (case.removesuffix(".txt") + ".txt")
        if not path.is_file():
            raise ValueError(f"Test case not found: {path}")
        if path not in inputs:
            inputs.append(path)
    return inputs


def tokens(path):
    # Match CMake's existing ASCII-whitespace comparison, preserving line positions.
    text = path.read_bytes().decode("utf-8", errors="replace")
    line = 1
    previous = 0
    for match in re.finditer(r"[^ \t\r\n]+", text):
        line += text.count("\n", previous, match.start())
        previous = match.start()
        yield match.group(), line


def describe(token):
    if token is None:
        return "<missing>"
    value, line = token
    preview = repr(value[:TOKEN_LIMIT])
    if len(value) > TOKEN_LIMIT:
        preview += "..."
    return f"{preview} (line {line})"


def compare(expected, actual):
    differences = 0
    expected_count = actual_count = 0
    preview = []
    for index, (left, right) in enumerate(zip_longest(tokens(expected), tokens(actual)), 1):
        expected_count += left is not None
        actual_count += right is not None
        if (left[0] if left else None) != (right[0] if right else None):
            differences += 1
            if len(preview) < PREVIEW_LIMIT:
                preview.append((index, left, right))
    return differences, expected_count, actual_count, preview


def clip(value, limit=120):
    # Treat program and input contents as text, never terminal control sequences.
    value = "".join(char if char.isprintable() else " " for char in value)
    return value[:limit] + ("..." if len(value) > limit else "")


def preview_input(source):
    rows = []
    with source.open(encoding="utf-8", errors="replace") as stream:
        for number in range(1, 4):
            row = stream.readline(512)
            if not row:
                break
            rows.append(f"line {number}: {clip(row.rstrip())}")
            if not row.endswith("\n"):
                break
    return rows


def input_hints(source, expected, expected_count, preview):
    """Recognize counted rows, not problem semantics. Never claim a proven mapping."""
    with source.open(encoding="utf-8", errors="replace") as stream:
        header = stream.readline(128).strip()
        if not re.fullmatch(r"[0-9]+", header) or int(header) != expected_count:
            return {}
        wanted = {index for index, _, _ in preview}
        hints = {}
        row_count = 0
        for row_count, row in enumerate(stream, 1):
            if not row.strip() or row_count > expected_count:
                return {}
            if row_count in wanted:
                hints[row_count] = clip(row.strip())
        if row_count != expected_count:
            return {}
    # Require exactly one expected answer token per physical output line.
    with expected.open(encoding="utf-8", errors="replace") as stream:
        line_count = 0
        for line_count, row in enumerate(stream, 1):
            if len(row.split()) != 1:
                return {}
        if line_count != expected_count:
            return {}
    return hints


def make_console():
    try:
        from rich.console import Console
    except ImportError:
        # Direct CMake targets can use a system Python outside the uv environment.
        return None
    return Console(file=sys.stdout, highlight=False, markup=False)


def display_path(path):
    try:
        return str(path.relative_to(Path.cwd()))
    except ValueError:
        return str(path)


def render_case(console, source, reason, details, preview, hints, input_preview, report):
    from rich import box
    from rich.table import Table
    from rich.text import Text

    if not reason:
        console.print(f"PASS: {source.name}", style="green")
        return
    console.print()
    console.print(Text(f"FAIL: {source.name}  {reason}", style="bold red"))
    if preview:
        console.print(details[0], style="dim")
        if hints:
            console.print("Input rows are positional hints, assuming one answer per input row.", style="dim")
        if console.width >= 70:
            table = Table(box=box.ROUNDED, header_style="bold cyan", expand=True)
            table.add_column("Token", justify="right", no_wrap=True)
            if hints:
                table.add_column("Input row", style="cyan", ratio=2)
            table.add_column("Expected", style="green", ratio=2)
            table.add_column("Actual", style="red", ratio=2)
            for index, left, right in preview:
                row = [str(index)]
                if hints:
                    row.append(hints.get(index, "<no input row>"))
                row.extend([describe(left), describe(right)])
                table.add_row(*(Text(value) for value in row))
            console.print(table)
        else:
            for index, left, right in preview:
                console.print(f"  token {index}", style="bold")
                if index in hints:
                    console.print(f"    input row {index}: {hints[index]}", style="cyan")
                console.print(f"    expected {describe(left)}", style="green")
                console.print(f"    actual {describe(right)}", style="red")
    if input_preview:
        console.print("Input preview (no query mapping)", style="cyan")
        for row in input_preview:
            console.print(Text("  " + row))
    for detail in details:
        if detail.startswith(("  ...", "  stderr:")):
            console.print(Text(detail, style="dim"))
    console.print(Text(f"  input: {display_path(source)}", style="dim"))
    console.print(Text(f"  report: {display_path(report)}", style="dim"))
    console.print()


def run_tests(program, test_dir, result_dir, cases="", timeout=10):
    inputs = select_inputs(test_dir, cases)
    result_dir.mkdir(parents=True, exist_ok=True)
    passed = failed = 0
    console = make_console()
    if console:
        console.rule("Local tests", style="cyan")
    for source in inputs:
        expected = test_dir / "out" / (source.stem + ".out")
        actual = result_dir / ("actual_" + source.name)
        stderr = result_dir / ("stderr_" + source.name)
        report = result_dir / ("report_" + source.name)
        details = []
        preview = []
        hints = {}
        if not expected.is_file():
            reason = "missing expected output"
            # Do not leave a previous run's artifacts looking current.
            actual.unlink(missing_ok=True)
            stderr.unlink(missing_ok=True)
        else:
            try:
                with source.open("rb") as stdin, actual.open("wb") as stdout, stderr.open("wb") as errors:
                    result = subprocess.run([str(program)], stdin=stdin, stdout=stdout,
                                            stderr=errors, timeout=timeout)
                if result.returncode < 0:
                    reason = f"crash: {source.name} (signal {-result.returncode})"
                elif result.returncode:
                    reason = f"crash: {source.name} (exit code {result.returncode})"
                else:
                    count, expected_count, actual_count, preview = compare(expected, actual)
                    reason = ""
                    if count:
                        reason = f"wrong answer, {count} differing tokens"
                        if expected_count != actual_count:
                            kind = "missing" if actual_count < expected_count else "extra"
                            reason += f", {abs(expected_count - actual_count)} {kind} output tokens"
                        hints = input_hints(source, expected, expected_count, preview)
                        details = [f"  tokens: expected {expected_count}, actual {actual_count}"]
                        if hints:
                            details.append("  Input rows below are positional hints, assuming one answer per input row.")
                        for index, left, right in preview:
                            details.append(f"  token {index}: expected {describe(left)}, actual {describe(right)}")
                            if index in hints:
                                details.append(f"    input row {index} (file line {index + 1}): {hints[index]}")
                        if count > len(preview):
                            details.append(f"  ... {count - len(preview)} more differences")
            except subprocess.TimeoutExpired:
                reason = f"timeout after {timeout:g}s"
            except OSError as exc:
                reason = f"could not run program: {exc}"
            if reason and stderr.is_file() and stderr.stat().st_size:
                with stderr.open("rb") as errors:
                    snippet = errors.read(STDERR_LIMIT).decode("utf-8", errors="replace")
                details.append("  stderr: " + repr(snippet))
                if stderr.stat().st_size > STDERR_LIMIT:
                    details.append(f"  ... stderr truncated; full stderr: {stderr}")
        input_preview = []
        if reason and not hints:
            input_preview = preview_input(source)
            details.extend(["  Input preview (no query mapping):", *[f"    {row}" for row in input_preview]])
        if reason:
            failed += 1
            lines = [f"FAIL: {source.name}: {reason}", *details,
                     f"  input: {source}", f"  expected: {expected}", f"  actual: {actual}",
                     f"  stderr file: {stderr}"]
        else:
            passed += 1
            lines = [f"PASS: {source.name}"]
        report.write_text("\n".join(lines) + "\n", encoding="utf-8")
        if console:
            render_case(console, source, reason, details, preview, hints, input_preview, report)
        else:
            print("\n".join(lines), flush=True)
    summary = f"Results: {passed} passed, {failed} failed out of {len(inputs)} tests"
    if console:
        console.print(summary, style="bold red" if failed else "bold green")
        if failed:
            console.print(f"Outputs and reports: {display_path(result_dir)}", style="dim")
    else:
        print(summary, flush=True)
        if failed:
            print(f"Outputs and reports: {result_dir}", flush=True)
    return 1 if failed else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--program", type=Path, required=True)
    parser.add_argument("--test-dir", type=Path, required=True)
    parser.add_argument("--result-dir", type=Path, required=True)
    parser.add_argument("--cases", default=os.environ.get("CSES_TEST_CASES", ""))
    args = parser.parse_args()
    try:
        return run_tests(args.program.resolve(), args.test_dir, args.result_dir, args.cases)
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
