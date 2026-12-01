"""Explicit bulk restoration skips complete sets and preserves local work."""

import contextlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import urllib.error
import zipfile

import download_tests as command


def test_archive():
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        archive.writestr("1.in", "input\n")
        archive.writestr("1.out", "output\n")
    return data.getvalue()


class DownloadTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for problem_id, name in (("1234", "main"), ("2345", "rows")):
            folder = self.root / "problems" / problem_id
            folder.mkdir(parents=True)
            (folder / (name + ".cpp")).write_text("my solution\n")
            (folder / "CMakeLists.txt").write_text("# Local configuration\n")
        self.data = test_archive()

    def invoke(self, *args, download=None):
        output = io.StringIO()
        with patch.object(command, "ROOT", self.root), \
                patch("sys.argv", ["download_tests.py", *args]), \
                patch("builtins.input", return_value=""), \
                patch.object(command, "get_credentials", return_value=("user", "secret")) as credentials, \
                patch.object(command, "download_tests", side_effect=download, return_value=self.data) as request, \
                contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            result = command.main()
        return result, output.getvalue(), credentials, request

    def test_all_restores_missing_sets_including_variant_only_problems(self):
        sources = {path: path.read_bytes() for path in self.root.rglob("*") if path.is_file()}
        result, output, credentials, request = self.invoke("--all")
        self.assertEqual(result, 0, output)
        self.assertEqual([call.args[0] for call in request.call_args_list], ["1234", "2345"])
        credentials.assert_called_once_with(None, root=self.root)
        for problem_id in ("1234", "2345"):
            self.assertTrue(command.has_tests(self.root / "problems" / problem_id))
        self.assertEqual(sources, {path: path.read_bytes() for path in sources})
        self.assertFalse((self.root / "build").exists())
        self.assertNotIn("secret", output)
        result, output, credentials, request = self.invoke("--all")
        self.assertEqual(result, 0, output)
        credentials.assert_not_called()
        request.assert_not_called()

    def test_complete_custom_tests_are_skipped(self):
        folder = self.root / "problems/1234"
        (folder / "in").mkdir()
        (folder / "out").mkdir()
        (folder / "in/custom.txt").write_text("custom input")
        (folder / "out/custom.out").write_text("custom answer")
        result, output, _, request = self.invoke("--all")
        self.assertEqual(result, 0, output)
        request.assert_called_once_with("2345", "user", "secret")
        self.assertEqual((folder / "in/custom.txt").read_text(), "custom input")

    def test_partial_conflicting_tests_are_never_overwritten(self):
        folder = self.root / "problems/1234"
        (folder / "in").mkdir()
        (folder / "in/1.txt").write_text("custom input")
        result, output, _, _ = self.invoke("--all")
        self.assertEqual(result, 1, output)
        self.assertEqual((folder / "in/1.txt").read_text(), "custom input")
        self.assertFalse((folder / "out").exists())

    def test_single_problem_and_username_still_work(self):
        result, output, credentials, request = self.invoke("2345", "--username=alice")
        self.assertEqual(result, 0, output)
        credentials.assert_called_once_with("alice", root=self.root)
        request.assert_called_once_with("2345", "user", "secret")
        self.assertFalse((self.root / "problems/1234/in").exists())

    def test_failure_can_be_retried_without_redownloading_completed_sets(self):
        result, _, _, _ = self.invoke("--all", download=[self.data, urllib.error.URLError("offline")])
        self.assertEqual(result, 1)
        result, output, _, request = self.invoke("--all")
        self.assertEqual(result, 0, output)
        request.assert_called_once_with("2345", "user", "secret")

    def test_empty_repository_does_not_request_credentials(self):
        for path in (self.root / "problems").glob("*/*"):
            path.unlink()
        result, output, credentials, request = self.invoke("--all")
        self.assertEqual(result, 0, output)
        credentials.assert_not_called()
        request.assert_not_called()

    def test_invalid_or_ambiguous_targets_are_rejected(self):
        for args in (("1234", "--all"), ("../1234",), ("9999",)):
            with self.subTest(args=args), self.assertRaises(SystemExit) as error:
                self.invoke(*args)
            self.assertEqual(error.exception.code, 2)
