"""Editor shortcuts are tested without launching any real editors."""

import contextlib
import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import open_problem


class OpenProblemTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(patch.object(open_problem, "ROOT", self.root))
        stack.enter_context(patch.dict(os.environ, {}, clear=True))
        stack.enter_context(patch.object(open_problem.shutil, "which", side_effect=lambda name: name))

    def test_default_and_standard_editor_variables(self):
        self.assertEqual(open_problem.editor_command(), ["code"])
        with patch.dict(os.environ, {"EDITOR": "vim -n"}):
            self.assertEqual(open_problem.editor_command(), ["vim", "-n"])
            with patch.dict(os.environ, {"VISUAL": "nvim"}):
                self.assertEqual(open_problem.editor_command(), ["nvim"])

    def test_dotenv_environment_and_explicit_precedence(self):
        (self.root / ".env").write_text('CSES_EDITOR="code --wait"\n')
        with patch.dict(os.environ, {"EDITOR": "vim"}):
            self.assertEqual(open_problem.editor_command(), ["code", "--wait"])
            with patch.dict(os.environ, {"CSES_EDITOR": "nvim"}):
                self.assertEqual(open_problem.editor_command(), ["nvim"])
                self.assertEqual(open_problem.editor_command("vim -n"), ["vim", "-n"])

    def test_local_editor_overrides_legacy_settings(self):
        (self.root / ".env").write_text("CSES_EDITOR=vim\n")
        (self.root / ".env.local").write_text("CSES_EDITOR=code --wait\n")
        self.assertEqual(open_problem.editor_command(), ["code", "--wait"])
        with patch.dict(os.environ, {"CSES_EDITOR": "nvim"}):
            self.assertEqual(open_problem.editor_command(), ["nvim"])
            self.assertEqual(open_problem.editor_command("vim -n"), ["vim", "-n"])

    def test_quoted_executable_and_no_shell_expansion(self):
        self.assertEqual(open_problem.editor_command('"/path with spaces/editor" --wait'),
                         ["/path with spaces/editor", "--wait"])
        self.assertEqual(open_problem.editor_command("code $(touch nope)"),
                         ["code", "$(touch", "nope)"])
        self.assertFalse((self.root / "nope").exists())

    def test_opens_only_the_solution(self):
        source = self.root / "problems/1069/main.cpp"
        source.parent.mkdir(parents=True)
        source.write_text("int main() {}\n")
        with patch("sys.argv", ["open_problem.py", "1069", "--editor", "vim -n"]), \
                patch.object(open_problem.subprocess, "run") as run:
            run.return_value.returncode = 0
            self.assertEqual(open_problem.main(), 0)
            run.assert_called_once_with(["vim", "-n", str(source)], cwd=self.root)

    def test_resolves_editor_launcher_before_starting(self):
        source = self.root / "problems/1069/main.cpp"
        source.parent.mkdir(parents=True)
        source.write_text("int main() {}\n")
        launcher = str(self.root / "VS Code" / "bin" / "code.cmd")
        with patch("sys.argv", ["open_problem.py", "1069"]), \
                patch.object(open_problem.shutil, "which", return_value=launcher) as which, \
                patch.object(open_problem.subprocess, "run") as run:
            run.return_value.returncode = 0
            self.assertEqual(open_problem.main(), 0)
            which.assert_called_once_with("code")
            run.assert_called_once_with([launcher, str(source)], cwd=self.root)

    def test_open_named_variant(self):
        source = self.root / "problems/1069/rows.cpp"
        source.parent.mkdir(parents=True)
        source.write_text("// Named solution\n")
        (source.parent / "main.cpp").write_text("// Default solution\n")
        with patch("sys.argv", ["open_problem.py", "1069", "--variant", "rows", "--editor", "vim"]), \
                patch.object(open_problem.subprocess, "run") as run:
            run.return_value.returncode = 0
            self.assertEqual(open_problem.main(), 0)
            run.assert_called_once_with(["vim", str(source)], cwd=self.root)

    def test_open_uses_saved_default_without_copying_main(self):
        folder = self.root / "problems/1069"
        folder.mkdir(parents=True)
        (folder / "main.cpp").write_text("// Original\n")
        (folder / "rows.cpp").write_text("// Named solution\n")
        (folder / "CMakeLists.txt").write_text('set(CSES_DEFAULT_VARIANT "rows")\n')
        with patch("sys.argv", ["open_problem.py", "1069", "--editor", "vim"]), \
                patch.object(open_problem.subprocess, "run") as run:
            run.return_value.returncode = 0
            self.assertEqual(open_problem.main(), 0)
            run.assert_called_once_with(["vim", str(folder / "rows.cpp")], cwd=self.root)
        self.assertEqual((folder / "main.cpp").read_text(), "// Original\n")

    def test_missing_variant_does_not_open_default(self):
        folder = self.root / "problems/1069"
        folder.mkdir(parents=True)
        (folder / "main.cpp").write_text("// Default\n")
        with patch("sys.argv", ["open_problem.py", "1069", "--variant", "missing"]), \
                patch.object(open_problem.subprocess, "run") as run, \
                contextlib.redirect_stderr(io.StringIO()) as errors:
            self.assertEqual(open_problem.main(), 1)
            self.assertIn("Available variants: main", errors.getvalue())
            run.assert_not_called()

    def test_missing_problem_does_not_launch_editor(self):
        with patch("sys.argv", ["open_problem.py", "1069"]), \
                patch.object(open_problem.subprocess, "run") as run, \
                contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(open_problem.main(), 1)
            run.assert_not_called()

    def test_invalid_id(self):
        with patch("sys.argv", ["open_problem.py", "../1069"]), \
                contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            open_problem.main()

    def test_missing_editor_is_reported(self):
        source = self.root / "problems/1069/main.cpp"
        source.parent.mkdir(parents=True)
        source.write_text("")
        with patch("sys.argv", ["open_problem.py", "1069"]), \
                patch.object(open_problem.subprocess, "run", side_effect=FileNotFoundError), \
                contextlib.redirect_stderr(io.StringIO()) as errors:
            self.assertEqual(open_problem.main(), 1)
            self.assertIn("Editor executable not found", errors.getvalue())


if __name__ == "__main__":
    unittest.main()
