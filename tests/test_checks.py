import sys
import unittest
from pathlib import Path

from helpers import TempRepoCase

from harness.checks import run_criterion, sanitize
from harness.contract import Criterion


def command(argv, **extra):
    return Criterion("AC-1", "command check", dict({"type": "command", "argv": argv}, **extra))


class CommandCheckTests(TempRepoCase):
    def test_pass_on_expected_exit(self):
        result = run_criterion(command(["{python}", "-c", "print('hello')"]), self.root)
        self.assertEqual(result.status, "pass")
        self.assertEqual(result.detail["exit_code"], 0)
        self.assertEqual(result.detail["argv"][0], "{python}")
        self.assertIn("hello", result.detail["output_tail"])
        self.assertEqual(len(result.detail["stdout_sha256"]), 64)

    def test_fail_on_unexpected_exit(self):
        result = run_criterion(command(["{python}", "-c", "raise SystemExit(3)"]), self.root)
        self.assertEqual((result.status, result.detail["exit_code"]), ("fail", 3))

    def test_expected_nonzero_exit(self):
        result = run_criterion(command(["{python}", "-c", "raise SystemExit(2)"], expect_exit=2), self.root)
        self.assertEqual(result.status, "pass")

    def test_output_regex_must_match(self):
        """Exit code 0 is not enough when the evidence says nothing ran."""
        zero_tests = "import sys; sys.stderr.write('Ran 0 tests in 0.000s\\n\\nOK\\n')"
        criterion = command(["{python}", "-c", zero_tests], expect_output_regex=r"Ran [1-9][0-9]* tests?")
        result = run_criterion(criterion, self.root)
        self.assertEqual(result.status, "fail")
        self.assertFalse(result.detail["output_regex_matched"])

    def test_timeout_is_an_error(self):
        result = run_criterion(command(["{python}", "-c", "import time; time.sleep(5)"], timeout_s=1), self.root)
        self.assertEqual(result.status, "error")
        self.assertIn("timed out", result.detail["error"])

    def test_missing_program_is_an_error(self):
        result = run_criterion(command(["definitely-not-a-real-program-xyz"]), self.root)
        self.assertEqual(result.status, "error")
        self.assertIn("program not found", result.detail["error"])

    def test_runs_in_repository_root(self):
        self.write("marker.txt", "here")
        result = run_criterion(command(["{python}", "-c", "open('marker.txt').read()"]), self.root)
        self.assertEqual(result.status, "pass")

    def test_output_is_sanitized(self):
        result = run_criterion(command(["{python}", "-c", "import os; print(os.getcwd())"]), self.root)
        self.assertNotIn(str(self.root), result.detail["output_tail"])
        self.assertIn("<repo>", result.detail["output_tail"])


class FileAndImportCheckTests(TempRepoCase):
    def test_file_exists(self):
        criterion = Criterion("AC-1", "d", {"type": "file_exists", "path": "src/app.py"})
        self.assertEqual(run_criterion(criterion, self.root).status, "fail")
        self.write("src/app.py", "")
        self.assertEqual(run_criterion(criterion, self.root).status, "pass")

    def imports(self, allowed):
        return Criterion("AC-1", "d", {"type": "python_imports", "paths": ["src/**"], "allowed": allowed})

    def test_imports_within_allowlist(self):
        self.write("src/app.py", "import os.path\nfrom json import loads\nfrom . import sibling\n")
        self.assertEqual(run_criterion(self.imports(["os", "json"]), self.root).status, "pass")

    def test_disallowed_import_including_nested_and_optional(self):
        self.write("src/app.py", "import os\n\ndef f():\n    try:\n        import requests\n    except ImportError:\n        pass\n")
        result = run_criterion(self.imports(["os"]), self.root)
        self.assertEqual(result.status, "fail")
        self.assertEqual(result.detail["violations"], [{"path": "src/app.py", "line": 5, "module": "requests"}])

    def test_syntax_error_is_an_error_not_a_pass(self):
        self.write("src/app.py", "def broken(:\n")
        self.assertEqual(run_criterion(self.imports(["os"]), self.root).status, "error")

    def test_no_matching_files_is_an_error_not_a_pass(self):
        result = run_criterion(self.imports(["os"]), self.root)
        self.assertEqual(result.status, "error")
        self.assertIn("nothing was verified", result.detail["error"])


class SanitizeTests(unittest.TestCase):
    def test_replaces_interpreter_path(self):
        self.assertEqual(sanitize(f"{sys.executable} -V", root=Path("/nonexistent")), "{python} -V")


if __name__ == "__main__":
    unittest.main()
