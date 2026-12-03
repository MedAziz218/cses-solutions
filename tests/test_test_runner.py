"""Focused diagnostics checks without CMake's build-tool error wrappers."""

import contextlib
import io
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import test_runner
from tests.helpers import ECHO_SOURCE, compile_program


class DiagnosticsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.echo = compile_program(temp.name, "echo", ECHO_SOURCE)
        cls.noisy = compile_program(temp.name, "noisy", '''
#include <iostream>
int main() { for (int i=0; i<10000; ++i) std::cerr << 'x'; return 2; }
''')

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / "in").mkdir()
        (self.root / "out").mkdir()
        self.results = self.root / "results"

    def case(self, actual, expected):
        (self.root / "in/1.txt").write_text(actual)
        (self.root / "out/1.out").write_text(expected)

    def run_case(self, program=None, width=None, color=False):
        output = io.StringIO()
        console = None
        if width is not None:
            from rich.console import Console
            console = Console(file=output, width=width, force_terminal=color,
                              highlight=False, markup=False)
        with contextlib.redirect_stdout(output), patch.object(test_runner, "make_console", return_value=console):
            status = test_runner.run_tests(program or self.echo, self.root, self.results)
        return status, output.getvalue()

    def test_counted_input_rows_are_shown_as_hints(self):
        self.case("3\n0 3\n4 8\n5 10\n", "NO\nYES\nYES\n")
        status, text = self.run_case()
        self.assertEqual(status, 1)
        self.assertIn("input row 2 (file line 3): 4 8", text)
        self.assertIn("assuming one answer per input row", text)
        self.assertIn("input row 2", (self.results / "report_1.txt").read_text())

    def test_unrecognized_inputs_show_preview_not_mapping(self):
        for source, expected in (("3\n1 2 3\n", "YES NO YES"),
                                 ("2\n1 2\n3 4\n", "YES NO\n"),
                                 ("2\n1 2\n", "YES\nNO\n")):
            with self.subTest(source=source, expected=expected):
                self.case(source, expected)
                status, text = self.run_case()
                self.assertEqual(status, 1)
                self.assertIn("Input preview (no query mapping)", text)
                self.assertNotIn("file line", text)

    def test_rich_table_colors_and_plain_report(self):
        self.case("2\n0 3\n4 8\n", "NO\nYES\n")
        status, text = self.run_case(width=100, color=True)
        self.assertEqual(status, 1)
        for value in ("Input row", "Expected", "Actual", "0 3", "4 8", "\x1b["):
            self.assertIn(value, text)
        report = (self.results / "report_1.txt").read_text()
        self.assertNotIn("\x1b[", report)
        self.assertIn("token 2:", report)

    def test_narrow_terminal_uses_stacked_diagnostics(self):
        self.case("2\n0 3\n4 8\n", "NO\nYES\n")
        _, text = self.run_case(width=38)
        self.assertIn("input row 2: 4 8", text)
        self.assertNotIn("╭", text)
        self.assertNotIn("\x1b[", text)

    def test_input_control_sequences_are_not_rendered(self):
        self.case("1\n\x1b[31m[bold]value\n", "NO\n")
        _, text = self.run_case(width=100)
        self.assertNotIn("\x1b[31m", text)
        self.assertIn("[bold]value", text)

    def test_whitespace_is_ignored(self):
        self.case("YES\tNO\nYES\r\n", " YES \nNO YES ")
        status, text = self.run_case()
        self.assertEqual(status, 0, text)

    def test_line_positions_and_counts(self):
        self.case("YES\nNO\nYES\n", "YES\nYES\nNO\n")
        status, text = self.run_case()
        self.assertEqual(status, 1)
        self.assertIn("2 differing tokens", text)
        self.assertIn("token 2: expected 'YES' (line 2), actual 'NO' (line 2)", text)
        self.assertEqual((self.results / "actual_1.txt").read_text(), "YES\nNO\nYES\n")
        self.assertIn("wrong answer", (self.results / "report_1.txt").read_text())

    def test_large_output_is_bounded(self):
        self.case("NO\n" * 100000, "YES\n" * 100000)
        status, text = self.run_case()
        self.assertEqual(status, 1)
        self.assertIn("100000 differing tokens", text)
        self.assertIn("99995 more differences", text)
        self.assertEqual(text.count(": expected 'YES'"), 5)
        self.assertLess(len(text), 2000)
        self.assertEqual((self.results / "actual_1.txt").stat().st_size, 300000)

    def test_extra_and_missing_output(self):
        for actual, expected, kind in (("a b", "a", "extra"), ("a", "a b", "missing"),
                                       ("", "a", "missing"), ("a", "", "extra")):
            with self.subTest(kind=kind, actual=actual):
                self.case(actual, expected)
                status, text = self.run_case()
                self.assertEqual(status, 1)
                self.assertIn(f"1 {kind} output tokens", text)
                self.assertIn("<missing>", text)

    def test_single_large_token_is_truncated(self):
        self.case("b" * 100000, "a" * 100000)
        status, text = self.run_case()
        self.assertEqual(status, 1)
        self.assertLess(len(text), 1500)

    def test_stderr_is_bounded_and_saved(self):
        self.case("", "YES")
        status, text = self.run_case(self.noisy)
        self.assertEqual(status, 1)
        self.assertIn("exit code 2", text)
        self.assertIn("stderr truncated", text)
        self.assertLess(len(text), 3500)
        self.assertEqual((self.results / "stderr_1.txt").stat().st_size, 10000)

    def test_timeout_and_signal_classification(self):
        self.case("", "YES")
        for outcome, label in ((subprocess.TimeoutExpired("echo", 10), "timeout after 10s"),
                               (subprocess.CompletedProcess([], -11), "signal 11")):
            with self.subTest(label=label):
                kwargs = {"side_effect": outcome} if isinstance(outcome, Exception) else {"return_value": outcome}
                with patch.object(test_runner.subprocess, "run", **kwargs):
                    status, text = self.run_case()
                self.assertEqual(status, 1)
                self.assertIn(label, text)

    def test_missing_expected_removes_stale_artifacts(self):
        self.case("YES", "YES")
        self.run_case()
        (self.root / "out/1.out").unlink()
        status, text = self.run_case()
        self.assertEqual(status, 1)
        self.assertIn("missing expected output", text)
        self.assertFalse((self.results / "actual_1.txt").exists())
        self.assertFalse((self.results / "stderr_1.txt").exists())

    def test_launch_error(self):
        self.case("", "YES")
        status, text = self.run_case(self.root / "nonexistent")
        self.assertEqual(status, 1)
        self.assertIn("could not run program", text)


if __name__ == "__main__":
    unittest.main()
