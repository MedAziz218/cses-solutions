"""Named solution selection and end-to-end Just/CMake integration."""

import io
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import add_problem
import variants
from tests.helpers import EXE_SUFFIX, copy_project_config, workspace_env

ROOT = Path(__file__).resolve().parents[1]


def program(label):
    return '#include <iostream>\nint main() { std::cout << "' + label + '\\n"; }\n'


class SelectionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.folder = self.root / "problems/1234"
        self.folder.mkdir(parents=True)
        (self.folder / "CMakeLists.txt").write_text("# Existing problem configuration\n")
        (self.folder / "main.cpp").write_text("original solution")

    def test_default_remains_main_when_variants_exist(self):
        variants.create_variant(self.root, "1234", "rows")
        for selection in ("", "main"):
            solution = variants.resolve_solution(self.root, "1234", selection)
            self.assertEqual(solution.name, "main")
            self.assertEqual(solution.source, self.folder / "main.cpp")
            self.assertEqual(solution.target, "problem_1234")

    def test_named_variant_has_distinct_targets_and_binary(self):
        source = variants.create_variant(self.root, "1234", "rows-fast")
        self.assertEqual(source.read_text(), add_problem.STARTER)
        solution = variants.resolve_solution(self.root, "1234", "rows-fast")
        self.assertEqual(solution.target, "problem_1234__rows-fast")
        self.assertEqual(solution.test_target, "test_1234__rows-fast")
        self.assertEqual(solution.binary, self.root / ("build/problems/1234/solutions/problem_1234__rows-fast" + EXE_SUFFIX))
        self.assertEqual((self.folder / "main.cpp").read_text(), "original solution")
        self.assertEqual((self.folder / "CMakeLists.txt").read_text(), "# Existing problem configuration\n")

    def test_no_overwrite_and_reserved_or_unsafe_names(self):
        path = variants.create_variant(self.root, "1234", "rows")
        path.write_text("my work")
        with self.assertRaises(ValueError):
            variants.create_variant(self.root, "1234", "rows")
        self.assertEqual(path.read_text(), "my work")
        for name in ("main", "", "../rows", "two words", "3rows", "rows.cpp"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                variants.create_variant(self.root, "1234", name)

    def test_missing_selection_lists_options_without_falling_back(self):
        variants.create_variant(self.root, "1234", "rows")
        with self.assertRaisesRegex(ValueError, "Available variants: main, rows"):
            variants.resolve_solution(self.root, "1234", "missing")
        (self.folder / "main.cpp").unlink()
        with self.assertRaisesRegex(ValueError, "No main.cpp.*rows"):
            variants.resolve_solution(self.root, "1234")
        self.assertEqual(variants.resolve_solution(self.root, "1234", "rows").name, "rows")

    def test_listing_ignores_invalid_names_and_reserved_main(self):
        variants.create_variant(self.root, "1234", "rows")
        for name in ("bad.name.cpp", "123.cpp"):
            (self.folder / name).write_text("ignored")
        helper = self.folder / "helpers"
        helper.mkdir()
        (helper / "utility.cpp").write_text("// Not a standalone variant")
        self.assertEqual(list(variants.available_variants(self.folder)), ["main", "rows"])

    def test_set_main_changes_only_the_configuration(self):
        source = variants.create_variant(self.root, "1234", "rows")
        config = self.folder / "CMakeLists.txt"
        original_config = config.read_text()
        contents = {p.name: p.read_bytes() for p in self.folder.glob("*.cpp")}
        variants.set_default_variant(self.root, "1234", "rows")
        self.assertEqual(config.read_text(), 'set(CSES_DEFAULT_VARIANT "rows")\n\n' + original_config)
        self.assertEqual(contents, {p.name: p.read_bytes() for p in self.folder.glob("*.cpp")})
        self.assertEqual(variants.resolve_solution(self.root, "1234").source, source)
        self.assertEqual(variants.resolve_solution(self.root, "1234", "main").source, self.folder / "main.cpp")
        self.assertEqual(list(self.folder.glob("previous-main*")), [])
        timestamp = config.stat().st_mtime_ns
        variants.set_default_variant(self.root, "1234", "rows")
        self.assertEqual(config.stat().st_mtime_ns, timestamp)
        variants.set_default_variant(self.root, "1234", "main")
        self.assertEqual(variants.default_variant(self.folder), "main")
        self.assertEqual(config.read_text().count("set(CSES_DEFAULT_VARIANT"), 1)

    def test_set_main_without_main_does_not_create_it(self):
        variants.create_variant(self.root, "1234", "rows")
        (self.folder / "main.cpp").unlink()
        variants.set_default_variant(self.root, "1234", "rows")
        self.assertFalse((self.folder / "main.cpp").exists())
        self.assertEqual(variants.resolve_solution(self.root, "1234").name, "rows")

    def test_missing_variant_cannot_change_default(self):
        config = self.folder / "CMakeLists.txt"
        original = config.read_bytes()
        with self.assertRaises(ValueError):
            variants.set_default_variant(self.root, "1234", "missing")
        self.assertEqual(config.read_bytes(), original)

    def test_deleted_saved_default_never_falls_back(self):
        source = variants.create_variant(self.root, "1234", "rows")
        variants.set_default_variant(self.root, "1234", "rows")
        source.unlink()
        with self.assertRaisesRegex(ValueError, "Default variant 'rows' not found"):
            variants.resolve_solution(self.root, "1234")
        self.assertEqual(variants.resolve_solution(self.root, "1234", "main").name, "main")
        variants.set_default_variant(self.root, "1234", "main")
        self.assertEqual(variants.resolve_solution(self.root, "1234").name, "main")

    def test_invalid_or_duplicate_default_metadata_is_rejected(self):
        config = self.folder / "CMakeLists.txt"
        for setting in ('set(CSES_DEFAULT_VARIANT "../rows")',
                        'set(CSES_DEFAULT_VARIANT "main")\nset(CSES_DEFAULT_VARIANT "rows")',
                        'set(CSES_DEFAULT_VARIANT\n "rows")'):
            with self.subTest(setting=setting):
                config.write_text(setting + "\n")
                with self.assertRaises(ValueError):
                    variants.default_variant(self.folder)
        config.write_text('# set(CSES_DEFAULT_VARIANT "ignored")\nset(CSES_DEFAULT_VARIANT main) # valid\n')
        self.assertEqual(variants.default_variant(self.folder), "main")

    def test_failed_configuration_replace_preserves_original(self):
        variants.create_variant(self.root, "1234", "rows")
        config = self.folder / "CMakeLists.txt"
        original = config.read_bytes()
        with patch.object(variants.os, "replace", side_effect=OSError("Cannot replace")):
            with self.assertRaises(OSError):
                variants.set_default_variant(self.root, "1234", "rows")
        self.assertEqual(config.read_bytes(), original)
        self.assertEqual(list(self.folder.glob(".default-*.tmp")), [])

    def test_invalid_id_or_missing_problem(self):
        for problem_id in ("../1234", "0", "0001", "9999"):
            with self.subTest(problem_id=problem_id), self.assertRaises(ValueError):
                variants.resolve_solution(self.root, problem_id)


class VariantIntegrationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="cses-variant-test-")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        copy_project_config(self.root)
        shutil.copyfile(ROOT / "CMakeLists.txt", self.root / "CMakeLists.txt")
        shutil.copytree(ROOT / "scripts", self.root / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(ROOT / "cmake", self.root / "cmake")
        problems = self.root / "problems"
        problems.mkdir()
        shutil.copyfile(ROOT / "problems/CMakeLists.txt", problems / "CMakeLists.txt")
        self.folder = problems / "1234"
        self.folder.mkdir()
        data = io.BytesIO()
        with zipfile.ZipFile(data, "w") as archive:
            archive.writestr("1.in", "7\n")
            archive.writestr("1.out", "main\n")
            archive.writestr("2.in", "9\n")
            archive.writestr("2.out", "main\n")
        add_problem.prepare_problem(self.folder, "1234", data.getvalue())
        (self.folder / "main.cpp").write_text(program("main"))

    def command(self, args, expect=0, stdin=""):
        env = workspace_env()
        for key in ("MAKEFLAGS", "MFLAGS", "VARIANT", "V", "CSES_TEST_CASES"):
            env.pop(key, None)
        result = subprocess.run(args, cwd=self.root, env=env, input=stdin,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, expect, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def just(self, *args, expect=0):
        return self.command(["just", *args], expect=expect)

    def add_rows(self):
        self.just("add-variant", "1234", "rows")
        path = self.folder / "rows.cpp"
        self.assertEqual(path.read_text(), add_problem.STARTER)
        path.write_text(program("rows"))
        return path

    def test_add_and_list_commands_do_not_change_default(self):
        before = (self.folder / "main.cpp").read_bytes()
        config = (self.folder / "CMakeLists.txt").read_bytes()
        registry = (self.folder.parent / "CMakeLists.txt").read_bytes()
        self.add_rows()
        listing = self.just("list-variants", "1234")
        self.assertIn("main (default)", listing)
        self.assertIn(str(Path("problems/1234/rows.cpp")), listing)
        self.assertEqual((self.folder / "main.cpp").read_bytes(), before)
        self.assertEqual((self.folder / "CMakeLists.txt").read_bytes(), config)
        self.assertEqual((self.folder.parent / "CMakeLists.txt").read_bytes(), registry)
        output = self.just("run", "1234", "1")
        self.assertIn("Solution: 1234/main", output)
        self.assertIn("\nmain\n", output)

    def test_named_testing_uses_shared_inputs_and_separate_results(self):
        self.add_rows()
        self.just("test", "1234", "1")
        original = self.root / "build/problems/1234/actual_1.txt"
        self.assertEqual(original.read_text(), "main\n")
        (self.folder / "out/1.out").write_text("rows\n")
        output = self.just("variant=rows", "test", "1234", "1")
        self.assertIn("Solution: 1234/rows", output)
        self.assertIn("1 passed, 0 failed out of 1 tests", output)
        result = self.root / "build/problems/1234/solutions/rows/actual_1.txt"
        self.assertEqual(result.read_text(), "rows\n")
        self.assertEqual(original.read_text(), "main\n")

    def test_failed_just_test_has_no_build_error_cascade(self):
        (self.folder / "out/1.out").write_text("wrong\n")
        text = self.just("test", "1234", "1", expect=1)
        self.assertIn("wrong answer", text)
        self.assertIn("Expected", text)
        self.assertIn("Actual", text)
        self.assertIn("just v=main test 1234 CASE", text)
        self.assertNotIn("CMake Error", text)
        self.assertNotIn("CalledProcessError", text)
        self.assertNotIn("Error 2", text)

    def test_alias_and_conflicting_selectors(self):
        self.add_rows()
        output = self.just("v=rows", "run", "1234", "1,2")
        self.assertIn("Solution: 1234/rows", output)
        self.assertEqual(output.count("\nrows\n"), 2)
        matching = self.just("variant=rows", "v=rows", "build", "1234")
        self.assertIn("problem_1234__rows", matching)
        conflict = self.just("variant=rows", "v=other", "build", "1234", expect=1)
        self.assertIn("disagree", conflict)

    @unittest.skipUnless(shutil.which("just"), "just is optional")
    def test_just_alias_and_long_selector(self):
        self.command(["just", "add-variant", "1234", "rows"])
        (self.folder / "rows.cpp").write_text(program("rows"))
        for selector in ("variant=rows", "v=rows"):
            output = self.command(["just", selector, "run", "1234", "1"])
            self.assertIn("Solution: 1234/rows", output)
            self.assertIn("\nrows\n", output)
        self.assertIn("main (default)", self.command(["just", "list-variants", "1234"]))

    def test_missing_variant_fails_without_running_default(self):
        self.add_rows()
        output = self.just("variant=missing", "run", "1234", "1", expect=1)
        self.assertIn("Available variants: main, rows", output)
        self.assertNotIn("\nmain\n", output)

    def test_variant_only_problem_requires_explicit_selection(self):
        self.add_rows()
        (self.folder / "main.cpp").unlink()
        (self.folder / "out/1.out").write_text("rows\n")
        missing = self.just("run", "1234", "1", expect=1)
        self.assertIn("No main.cpp", missing)
        self.assertIn("rows", missing)
        output = self.just("variant=rows", "test", "1234", "1")
        self.assertIn("1 passed, 0 failed", output)
        self.assertIn("1234", self.just("list"))

    def test_added_removed_and_edited_variants_stay_incremental(self):
        self.just("build", "1234")
        default = self.root / ("build/problems/1234/problem_1234" + EXE_SUFFIX)
        default_time = default.stat().st_mtime_ns
        source = self.add_rows()
        os.utime(source, (1, 1))
        self.just("variant=rows", "build", "1234")
        self.assertEqual(default.stat().st_mtime_ns, default_time)
        binary = self.root / ("build/problems/1234/solutions/problem_1234__rows" + EXE_SUFFIX)
        stamp = self.root / "build/.configured"
        timestamps = (binary.stat().st_mtime_ns, stamp.stat().st_mtime_ns)
        self.just("variant=rows", "build", "1234")
        self.assertEqual(timestamps, (binary.stat().st_mtime_ns, stamp.stat().st_mtime_ns))
        source.write_text(program("edited"))
        output = self.just("variant=rows", "run", "1234", "1")
        self.assertIn("\nedited\n", output)
        self.assertGreater(binary.stat().st_mtime_ns, timestamps[0])
        self.assertEqual(stamp.stat().st_mtime_ns, timestamps[1])
        source.unlink()
        self.just("build", "1234")
        missing = self.just("variant=rows", "build", "1234", expect=1)
        self.assertIn("not found", missing)

    def test_set_main_persists_default_and_main_remains_an_override(self):
        source = self.add_rows()
        before = {path.name: path.read_bytes() for path in self.folder.glob("*.cpp")}
        self.just("set-main", "1234", "rows")
        self.assertEqual(before, {path.name: path.read_bytes() for path in self.folder.glob("*.cpp")})
        self.assertIn("rows (default)", self.just("list-variants", "1234"))
        output = self.just("run", "1234", "1")
        self.assertIn("Solution: 1234/rows", output)
        self.assertIn("\nrows\n", output)
        explicit_main = self.just("v=main", "run", "1234", "1")
        self.assertIn("Solution: 1234/main", explicit_main)
        self.assertIn("\nmain\n", explicit_main)
        (self.folder / "out/1.out").write_text("rows\n")
        tested = self.just("test", "1234", "1")
        self.assertIn("1 passed, 0 failed", tested)
        source.unlink()
        failure = self.just("run", "1234", "1", expect=1)
        self.assertIn("Default variant 'rows' not found", failure)
        self.just("set-main", "1234", "main")
        restored = self.just("run", "1234", "1")
        self.assertIn("\nmain\n", restored)

    @unittest.skipUnless(shutil.which("just"), "just is optional")
    def test_just_set_main_in_variant_only_folder(self):
        self.add_rows()
        (self.folder / "main.cpp").unlink()
        self.command(["just", "set-main", "1234", "rows"])
        output = self.command(["just", "run", "1234", "1"])
        self.assertIn("Solution: 1234/rows", output)
        self.assertIn("\nrows\n", output)
        self.assertFalse((self.folder / "main.cpp").exists())

    def test_helper_cpp_files_are_not_variants(self):
        helper = self.folder / "helpers"
        helper.mkdir()
        (helper / "utility.cpp").write_text("This is not a standalone program")
        self.just("build", "1234")
        self.assertNotIn("utility", self.just("list-variants", "1234"))

    def test_default_recipe_shows_help_without_building(self):
        output = self.just()
        self.assertIn("CSES workspace", output)
        self.assertFalse((self.root / "build").exists())
        self.assertFalse((self.root / ".env.local").exists())

    def test_build_without_id_builds_all_variants(self):
        self.add_rows()
        self.just("build")
        self.assertTrue((self.root / ("build/problems/1234/problem_1234" + EXE_SUFFIX)).is_file())
        self.assertTrue((self.root / ("build/problems/1234/solutions/problem_1234__rows" + EXE_SUFFIX)).is_file())


if __name__ == "__main__":
    unittest.main()
