"""Exercise the workspace CLI using isolated, offline problem folders."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from tests.helpers import copy_project_config, workspace_env

ROOT = Path(__file__).resolve().parents[1]


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="cses workspace ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        copy_project_config(self.root)
        shutil.copytree(ROOT / "scripts", self.root / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
        (self.root / "problems").mkdir()
        self.env = workspace_env()
        self.env.update({"COLUMNS": "88", "CMAKE_GENERATOR": "Ninja" if os.name == "nt" else "Unix Makefiles"})

    def command(self, *args, expected=0):
        result = subprocess.run(["just", *args], cwd=self.root, env=self.env,
                                input="", capture_output=True, text=True)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def problem(self, problem_id, name="main"):
        folder = self.root / "problems" / problem_id
        folder.mkdir()
        (folder / (name + ".cpp")).write_text("int main() {}\n")
        return folder

    def test_list_shows_titles_saved_defaults_and_test_availability(self):
        first = self.problem("1234")
        (first / "statement.md").write_text("# Example problem\n")
        (first / "rows.cpp").write_text("int main() {}\n")
        (first / "CMakeLists.txt").write_text('set(CSES_DEFAULT_VARIANT "rows")\n')
        (first / "in").mkdir()
        (first / "out").mkdir()
        (first / "in/1.txt").write_text("1\n")
        (first / "out/1.out").write_text("1\n")
        self.problem("2345", "named")
        output = self.command("list")
        self.assertIn("Example problem", output)
        self.assertIn("rows", output)
        self.assertIn("1 case", output)
        self.assertIn("choose variant", output)
        self.assertIn("not downloaded", output)
        self.assertIn("just download-tests ID", output)
        self.assertFalse((self.root / "build").exists())
        self.assertEqual(self.command("list", "--plain"), "1234\n2345\n")

    def test_empty_list_explains_how_to_start(self):
        self.assertIn("No problems yet", self.command("list"))
        self.assertEqual(self.command("list", "--plain"), "")

    def test_missing_saved_variant_does_not_claim_main_is_default(self):
        folder = self.problem("1234")
        (folder / "CMakeLists.txt").write_text('set(CSES_DEFAULT_VARIANT "rows")\n')
        self.assertIn("rows (missing)", self.command("list"))

    def test_narrow_layout_and_control_sequences_in_titles(self):
        folder = self.problem("1234")
        (folder / "statement.md").write_text("# A long title with \x1b[31m terminal escapes\n")
        self.env["COLUMNS"] = "40"
        output = self.command("list")
        self.assertNotIn("\x1b", output)
        self.assertIn("1234", output)
        self.env["COLUMNS"] = "20"
        self.assertIn("ID: 1234", self.command("list"))

    def test_default_command_shows_help_without_problem_artifacts(self):
        output = self.command()
        self.assertIn("CSES workspace", output)
        self.assertLess(output.index("CSES workspace"), output.index("[maintenance]"))
        self.assertFalse((self.root / "build").exists())
        self.assertFalse((self.root / ".env.local").exists())

    def test_init_does_not_read_credentials_or_configure_or_download(self):
        folder = self.problem("1234")
        (self.root / ".env.local").write_text("CSES_PASSWORD='malformed\n")
        output = self.command("init")
        self.assertIn("No CSES downloads", output)
        self.assertIn("just add ID", output)
        self.assertTrue((self.root / ".venv/pyvenv.cfg").is_file())
        self.assertFalse((self.root / "build").exists())
        self.assertFalse((folder / "in").exists())

    @unittest.skipUnless(os.name == "posix", "PTY interaction is checked on POSIX")
    def test_interactive_setup_hides_password_and_saves_after_confirmation(self):
        import pty
        import select
        import signal
        import time

        pid, descriptor = pty.fork()
        if pid == 0:
            os.chdir(self.root)
            os.execvpe("just", ["just", "setup"], self.env)
        output = bytearray()

        def expect(token):
            deadline = time.monotonic() + 30
            while token not in output:
                self.assertLess(time.monotonic(), deadline, output.decode(errors="replace"))
                if select.select([descriptor], [], [], 0.1)[0]:
                    try:
                        data = os.read(descriptor, 4096)
                    except OSError:
                        data = b""
                    self.assertTrue(data, output.decode(errors="replace"))
                    output.extend(data)

        try:
            expect(b"Username [")
            os.write(descriptor, b"fixture-user\n")
            expect(b"Password [")
            os.write(descriptor, b"fixture-hidden-password\n")
            expect(b"Editor [")
            os.write(descriptor, b"code --wait\n")
            expect(b"Save .env.local? [y/N]")
            self.assertFalse((self.root / ".env.local").exists())
            os.write(descriptor, b"y\n")
            expect(b"Saved .env.local.")
            _, status = os.waitpid(pid, 0)
            pid = None
            self.assertEqual(os.waitstatus_to_exitcode(status), 0)
            self.assertNotIn(b"fixture-hidden-password", output)
            self.assertIn('CSES_PASSWORD="fixture-hidden-password"',
                          (self.root / ".env.local").read_text())
        finally:
            os.close(descriptor)
            if pid is not None:
                try:
                    os.kill(pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
                os.waitpid(pid, 0)

    def test_bulk_download_skips_complete_sets_without_reading_credentials(self):
        folder = self.problem("1234")
        (folder / "in").mkdir()
        (folder / "out").mkdir()
        (folder / "in/1.txt").write_text("custom input\n")
        (folder / "out/1.out").write_text("custom output\n")
        (self.root / ".env.local").write_text("CSES_PASSWORD='malformed\n")
        output = self.command("download-tests", "--all")
        self.assertIn("Skipped 1 complete", output)
        self.assertIn("Nothing to download", output)
        self.assertEqual((folder / "in/1.txt").read_text(), "custom input\n")
        self.assertFalse((self.root / "build").exists())

    def test_setup_refuses_piped_input(self):
        output = self.command("setup", expected=1)
        self.assertIn("interactive terminal", output)
        self.assertFalse((self.root / ".env.local").exists())
