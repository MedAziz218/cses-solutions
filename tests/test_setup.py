"""Local settings setup must be explicit, lossless, and quiet about secrets."""

import contextlib
import getpass
import io
import os
from pathlib import Path
import stat
import tempfile
import unittest
from unittest.mock import patch

import cses_config
import setup_env


class SetupTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="cses settings ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.path = self.root / ".env.local"
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(patch.object(setup_env, "ROOT", self.root))
        stack.enter_context(patch("sys.argv", ["setup_env.py"]))
        stack.enter_context(patch.object(setup_env.sys.stdin, "isatty", return_value=True))
        stack.enter_context(patch.dict(os.environ, {}, clear=True))

    def invoke(self, inputs, password=""):
        stdout, stderr = io.StringIO(), io.StringIO()
        with patch("builtins.input", side_effect=inputs), \
                patch.object(setup_env.getpass, "getpass", return_value=password), \
                contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            result = setup_env.main()
        return result, stdout.getvalue() + stderr.getvalue()

    def test_saves_literal_values_without_printing_password(self):
        password = ' secret # $() = \\ "quoted" '
        result, output = self.invoke(["alice", '"C:/Program Files/Editor/editor.exe" --wait', "yes"], password)
        self.assertEqual(result, 0, output)
        self.assertEqual(cses_config.read_dotenv(self.root), {
            "CSES_USERNAME": "alice", "CSES_PASSWORD": password,
            "CSES_EDITOR": '"C:/Program Files/Editor/editor.exe" --wait',
        })
        self.assertNotIn(password, output)
        if os.name != "nt":
            self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o600)

    def test_keeps_existing_values_and_unrelated_settings(self):
        self.path.write_text('# personal settings\nCUSTOM=value\nCSES_USERNAME=alice\n'
                             'CSES_PASSWORD="saved-secret"\nCSES_EDITOR=vim\n')
        result, output = self.invoke(["", "", "y"])
        self.assertEqual(result, 0, output)
        self.assertEqual(cses_config.read_dotenv(self.root), {
            "CSES_USERNAME": "alice", "CSES_PASSWORD": "saved-secret", "CSES_EDITOR": "vim",
        })
        self.assertIn("# personal settings\nCUSTOM=value\n", self.path.read_text())
        self.assertNotIn("saved-secret", output)

    def test_clear_removes_local_and_legacy_defaults(self):
        legacy = self.root / ".env"
        original = "CSES_USERNAME=alice\nCSES_PASSWORD=old-secret\nCSES_EDITOR=vim\n"
        legacy.write_text(original)
        result, output = self.invoke(["-", "-", "y"], "-")
        self.assertEqual(result, 0, output)
        self.assertEqual(cses_config.read_dotenv(self.root), dict.fromkeys(setup_env.FIELD_ORDER, ""))
        self.assertEqual(legacy.read_text(), original)
        self.assertNotIn("old-secret", output)

    def test_environment_is_not_copied_into_the_file(self):
        with patch.dict(os.environ, {"CSES_PASSWORD": "environment-secret"}):
            result, output = self.invoke(["", "", "y"])
        self.assertEqual(result, 0, output)
        self.assertEqual(cses_config.read_dotenv(self.root)["CSES_PASSWORD"], "")
        self.assertNotIn("environment-secret", output)

    def test_cancel_never_creates_or_changes_files(self):
        for existing in (None, b"# existing\nCSES_USERNAME=alice\n"):
            for confirmation in ("", "no"):
                with self.subTest(existing=existing, confirmation=confirmation):
                    if existing is not None:
                        self.path.write_bytes(existing)
                    result, output = self.invoke(["bob", "vim", confirmation], "unsaved-secret")
                    self.assertEqual(result, 0, output)
                    self.assertEqual(self.path.read_bytes() if self.path.exists() else None, existing)
                    self.assertNotIn("unsaved-secret", output)

    def test_interrupt_and_eof_leave_existing_file_unchanged(self):
        original = b"CSES_USERNAME=alice\n"
        self.path.write_bytes(original)
        for interruption in (EOFError, KeyboardInterrupt):
            for stage in (0, 1, 2):
                with self.subTest(interruption=interruption, stage=stage):
                    result, _ = self.invoke([""] * stage + [interruption])
                    self.assertEqual(result, 0)
                    self.assertEqual(self.path.read_bytes(), original)

    def test_noninteractive_input_is_rejected_without_writes(self):
        with patch.object(setup_env.sys.stdin, "isatty", return_value=False):
            result, output = self.invoke([])
        self.assertEqual(result, 1)
        self.assertIn("interactive terminal", output)
        self.assertFalse(self.path.exists())

    def test_password_input_must_be_hidden(self):
        with patch.object(setup_env.getpass, "getpass", side_effect=getpass.GetPassWarning), \
                patch("builtins.input", return_value="alice"), \
                contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(setup_env.main(), 1)
        self.assertFalse(self.path.exists())

    def test_failed_replace_preserves_existing_file_and_removes_temporary(self):
        original = b"CSES_USERNAME=alice\n"
        self.path.write_bytes(original)
        with patch.object(setup_env.os, "replace", side_effect=OSError("replace failed")):
            result, _ = self.invoke(["bob", "vim", "y"])
        self.assertEqual(result, 1)
        self.assertEqual(self.path.read_bytes(), original)
        self.assertEqual(list(self.root.glob(".env.local-*")), [])

    def test_control_characters_cannot_inject_settings_or_escape_sequences(self):
        for password in ("secret\nINJECTED=value", "secret\x1b[31m", "secret\x00"):
            with self.subTest(password=password):
                result, output = self.invoke(["alice", "vim"], password)
                self.assertEqual(result, 1)
                self.assertFalse(self.path.exists())
                self.assertNotIn(password, output)

    def test_malformed_local_file_reports_error_without_exposing_value(self):
        original = b"CSES_PASSWORD='private-secret\n"
        self.path.write_bytes(original)
        result, output = self.invoke([])
        self.assertEqual(result, 1)
        self.assertNotIn("private-secret", output)
        self.assertEqual(self.path.read_bytes(), original)
