"""Check recipe argument forwarding without a shell or external services."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from tests.helpers import copy_project_config, workspace_env

ROOT = Path(__file__).resolve().parents[1]
PROBE = '''import json, os, sys
from pathlib import Path
Path("probe.json").write_text(json.dumps({
    "argv": sys.argv[1:],
    "stdin": sys.stdin.read(),
    "variant": os.environ.get("CSES_VARIANT"),
    "v": os.environ.get("CSES_V"),
    "jobs": os.environ.get("CSES_JOBS"),
}))
sys.exit(int(os.environ.get("PROBE_EXIT", "0")))
'''


class JustRecipeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="cses recipe test ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        copy_project_config(self.root)
        scripts = self.root / "scripts"
        scripts.mkdir()
        for name in ("build_problem", "run_problem", "open_problem", "submit",
                     "add_problem", "download_tests", "variants", "init", "list_problems", "setup_env"):
            (scripts / (name + ".py")).write_text(PROBE)
        shutil.copyfile(ROOT / "scripts/cli_ui.py", scripts / "cli_ui.py")
        self.just = shutil.which("just")
        self.assertIsNotNone(self.just)
        self.env = workspace_env()
        self.env.pop("PROBE_EXIT", None)
        if os.name == "nt":
            self.env["PATH"] = os.pathsep.join([
                str(Path(sys.executable).parent), str(Path(self.just).parent),
                str(Path(shutil.which("uv")).parent),
                str(Path(os.environ["SystemRoot"]) / "System32"),
            ])
            self.assertIsNone(shutil.which("sh", path=self.env["PATH"]))

    def invoke(self, *args, expected_exit=0):
        result = subprocess.run([self.just, *args], cwd=self.root, env=self.env,
                                input="recipe stdin\n", capture_output=True, text=True)
        self.assertEqual(result.returncode, expected_exit, result.stdout + result.stderr)
        return result

    def test_recipe_arguments_and_environment(self):
        literal = "two words & 'quotes' $HOME %PATH%;"
        cases = [
            (["build"], ["build", ""]),
            (["build", "1234"], ["build", "1234"]),
            (["test", "1234"], ["test", "1234", ""]),
            (["test", "1234", "1,3"], ["test", "1234", "1,3"]),
            (["test-all"], ["test-all"]),
            (["run", "1234"], ["1234", ""]),
            (["run", "1234", "2,3-5"], ["1234", "2,3-5"]),
            (["open", "1234"], ["1234", "--editor="]),
            (["open", "1234", literal], ["1234", "--editor=" + literal]),
            (["submit", "1234"], ["1234", ""]),
            (["submit", "1234", literal], ["1234", literal]),
            (["add", "1234"], ["1234", ""]),
            (["add", "1234", literal], ["1234", literal]),
            (["download-tests", "1234"], ["1234", "--username="]),
            (["download-tests", "1234", literal], ["1234", "--username=" + literal]),
            (["download-tests"], ["--all", "--username="]),
            (["download-tests", "--all"], ["--all", "--username="]),
            (["download-tests", "--all", literal], ["--all", "--username=" + literal]),
            (["add-variant", "1234", "rows"], ["add", "1234", "rows"]),
            (["list-variants", "1234"], ["list", "1234"]),
            (["set-main", "1234", "rows"], ["set-main", "1234", "rows"]),
            (["list"], []),
            (["list", "--plain"], ["--plain"]),
            (["init"], []),
            (["setup"], []),
            (["configure"], ["configure"]),
            (["clean"], ["clean"]),
            (["distclean"], ["distclean"]),
        ]
        for args, expected in cases:
            with self.subTest(args=args):
                self.invoke("variant=rows", "v=rows", "jobs=4", *args)
                probe = json.loads((self.root / "probe.json").read_text())
                self.assertEqual(probe, {"argv": expected, "stdin": "recipe stdin\n",
                                         "variant": "rows", "v": "rows", "jobs": "4"})

    def test_nonzero_exit_reaches_just(self):
        self.env["PROBE_EXIT"] = "17"
        self.invoke("list", expected_exit=17)

    def test_help_and_default_without_posix_shell_or_build(self):
        for args in (("help",), ()):
            with self.subTest(args=args):
                output = self.invoke(*args).stdout
                self.assertIn("CSES workspace", output)
                self.assertIn("download-tests", output)
                self.assertFalse((self.root / "probe.json").exists())
                self.assertFalse((self.root / "build").exists())

    def test_check_runs_unittest(self):
        tests = self.root / "tests"
        tests.mkdir()
        (tests / "__init__.py").touch()
        probe = PROBE.replace('sys.exit(int(os.environ.get("PROBE_EXIT", "0")))', '')
        (tests / "test_probe.py").write_text(probe + '''
import unittest
class ProbeTest(unittest.TestCase):
    def test_pass(self):
        pass
''')
        self.assertIn("test_pass", self.invoke("check").stderr)
