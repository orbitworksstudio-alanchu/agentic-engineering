import io
import json
import os
import re
from contextlib import redirect_stderr, redirect_stdout

from helpers import REPO, TempRepoCase, contract_text

from harness import __version__
from harness.cli import build_parser, main

CRITERIA = [{"id": "AC-1", "description": "module exists", "check": {"type": "file_exists", "path": "src/app.py"}}]


class CliTests(TempRepoCase):
    def setUp(self):
        super().setUp()
        self.init_repo({"contract.json": contract_text(acceptance_criteria=CRITERIA)})
        self.old_cwd = os.getcwd()
        os.chdir(self.root)
        self.addCleanup(os.chdir, self.old_cwd)

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(list(args))
        return code, out.getvalue(), err.getvalue()

    def test_validate_ok_and_invalid(self):
        code, out, _ = self.run_cli("validate", "contract.json")
        self.assertEqual(code, 0)
        self.assertIn("OK C-100", out)
        self.write("bad.json", json.dumps({"id": "nope"}))
        code, _, err = self.run_cli("validate", "bad.json")
        self.assertEqual(code, 3)
        self.assertIn("invalid contract", err)

    def test_missing_file_is_input_error(self):
        code, _, err = self.run_cli("validate", "missing.json")
        self.assertEqual(code, 3)
        self.assertIn("error:", err)

    def test_verify_exit_codes(self):
        code, out, _ = self.run_cli("verify", "contract.json", "--base", "base")
        self.assertEqual(code, 1)
        self.assertIn("verdict FAIL", out)

        self.write("src/app.py", "")
        code, _, _ = self.run_cli("verify", "contract.json", "--base", "base", "--out", "evidence")
        self.assertEqual(code, 0)
        self.assertTrue((self.root / "evidence" / "evidence.json").is_file())
        self.assertTrue((self.root / "evidence" / "evidence.md").is_file())

        self.assertEqual(self.run_cli("verify", "contract.json")[0], 2)
        self.assertEqual(self.run_cli("verify", "contract.json", "--allow-incomplete")[0], 0)

    def test_unknown_base_is_input_error(self):
        code, _, err = self.run_cli("verify", "contract.json", "--base", "nope")
        self.assertEqual(code, 3)
        self.assertIn("does not exist", err)

    def test_scope_command(self):
        self.write("src/app.py", "")
        self.assertEqual(self.run_cli("scope", "contract.json", "--base", "base")[0], 0)
        self.write("other.txt", "")
        code, out, _ = self.run_cli("scope", "contract.json", "--base", "base")
        self.assertEqual(code, 1)
        self.assertIn("VIOLATION other.txt", out)

    def test_scan_command(self):
        self.assertEqual(self.run_cli("scan")[0], 0)
        self.write("leak.txt", "AKIA" + "ABCDEFGHIJKLMNOP")
        code, out, _ = self.run_cli("scan")
        self.assertEqual(code, 1)
        self.assertIn("leak.txt:1:1: possible secret (aws-access-key-id)", out)

    def test_scan_outside_repository_is_input_error(self):
        for pattern in ["../elsewhere", "/etc"]:
            with self.subTest(pattern=pattern):
                code, _, err = self.run_cli("scan", pattern)
                self.assertEqual(code, 3)
                self.assertIn("error:", err)

    def test_scan_directory_argument_is_recursive(self):
        self.write("nested/deeper/leak.txt", "AKIA" + "ABCDEFGHIJKLMNOP")
        code, out, _ = self.run_cli("scan", "nested")
        self.assertEqual(code, 1)
        self.assertIn("nested/deeper/leak.txt", out)

    def test_handoff_and_review(self):
        self.write("src/app.py", "")
        self.run_cli("verify", "contract.json", "--base", "base", "--out", "ev")
        self.write("notes.json", json.dumps({"completed": ["Did the thing"]}))
        code, out, _ = self.run_cli("handoff", "contract.json", "--report", "ev/evidence.json", "--notes", "notes.json")
        self.assertEqual(code, 0)
        self.assertIn("Did the thing", out)
        code, _, _ = self.run_cli("review", "contract.json", "--report", "ev/evidence.json", "--out", "ev/review.md")
        self.assertEqual(code, 0)
        self.assertIn("Independent review", (self.root / "ev" / "review.md").read_text())

    def test_handoff_rejects_mismatched_contract(self):
        self.write("src/app.py", "")
        self.run_cli("verify", "contract.json", "--base", "base", "--out", "ev")
        self.write("contract.json", contract_text(acceptance_criteria=CRITERIA, title="Changed"))
        code, _, err = self.run_cli("handoff", "contract.json", "--report", "ev/evidence.json")
        self.assertEqual(code, 3)
        self.assertIn("does not match", err)
        # Reading the approved contract from the base revision works.
        code, _, _ = self.run_cli("handoff", "contract.json", "--base", "base", "--report", "ev/evidence.json")
        self.assertEqual(code, 0)

    def test_bad_notes_is_input_error(self):
        self.write("src/app.py", "")
        self.run_cli("verify", "contract.json", "--base", "base", "--out", "ev")
        self.write("notes.json", json.dumps({"todo": ["x"]}))
        code, _, err = self.run_cli("handoff", "contract.json", "--report", "ev/evidence.json", "--notes", "notes.json")
        self.assertEqual(code, 3)
        self.assertIn("unknown note keys", err)


class DocumentationClaimsTests(TempRepoCase):
    """Documentation must not describe commands or files that do not exist."""

    def test_documented_subcommands_exist(self):
        parser = build_parser()
        subparsers = next(a for a in parser._actions if a.dest == "command")
        known = set(subparsers.choices)
        for doc in ["README.md", "AGENTS.md", "docs/architecture.md", "docs/workflow.md"]:
            text = (REPO / doc).read_text(encoding="utf-8")
            used = set(re.findall(r"python -m harness (?:--root \S+ )?([a-z][a-z-]*)", text))
            with self.subTest(doc=doc):
                self.assertTrue(used <= known, f"{doc} mentions unknown subcommands {used - known}")

    def test_linked_repository_files_exist(self):
        for doc in ["README.md", "AGENTS.md", "docs/architecture.md", "docs/workflow.md"]:
            text = (REPO / doc).read_text(encoding="utf-8")
            base = (REPO / doc).parent
            for target in re.findall(r"\]\(((?!https?://|#)[^)#\s]+)", text):
                with self.subTest(doc=doc, link=target):
                    self.assertTrue((base / target).exists(), f"{doc} links to missing {target}")

    def test_version_flag(self):
        out = io.StringIO()
        with redirect_stdout(out):
            with self.assertRaises(SystemExit):
                main(["--version"])
        self.assertIn(__version__, out.getvalue())
