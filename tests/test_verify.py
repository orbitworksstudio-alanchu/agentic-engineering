import json

from helpers import TempRepoCase, contract_dict, contract_text

from harness.contract import parse
from harness.handoff import NotesError, next_action, render_handoff, render_review, validate_notes
from harness.verify import VerifyError, render_markdown, verify

CRITERIA = [
    {"id": "AC-1", "description": "module exists", "check": {"type": "file_exists", "path": "src/app.py"}},
    {"id": "AC-2", "description": "module runs",
     "check": {"type": "command", "argv": ["{python}", "src/app.py"], "expect_output_regex": "^ok$"}},
    {"id": "AC-3", "description": "no secrets", "check": {"type": "secret_scan", "paths": ["src/**"]}},
]


class VerifyTests(TempRepoCase):
    def setUp(self):
        super().setUp()
        self.init_repo({"contract.json": contract_text(acceptance_criteria=CRITERIA), "README.md": "r\n"})

    def run_verify(self, base="base"):
        return verify(self.root, self.root / "contract.json", base=base)

    def test_pass(self):
        self.write("src/app.py", "print('ok')\n")
        report = self.run_verify()
        self.assertEqual(report["verdict"], "pass")
        self.assertEqual(report["scope"]["changed"], ["src/app.py"])
        self.assertEqual(report["change_manifest"][0]["state"], "present")
        self.assertEqual(report["contract"]["integrity"]["status"], "pass")
        self.assertEqual(report["repository"]["base"], "base")
        json.dumps(report)  # must be serializable

    def test_failing_criterion(self):
        self.write("src/app.py", "print('not ok')\n")
        report = self.run_verify()
        self.assertEqual(report["verdict"], "fail")
        self.assertEqual([c["status"] for c in report["criteria"]], ["pass", "fail", "pass"])

    def test_scope_violation_fails_even_if_checks_pass(self):
        self.write("src/app.py", "print('ok')\n")
        self.write("README.md", "edited\n")
        report = self.run_verify()
        self.assertEqual(report["verdict"], "fail")
        self.assertEqual(report["scope"]["violations"][0]["path"], "README.md")

    def test_contract_is_read_from_base_revision(self):
        """Deleting a failing criterion from the working-tree contract does not help."""
        self.write("src/app.py", "print('not ok')\n")
        weakened = contract_dict(acceptance_criteria=[CRITERIA[0]])
        self.write("contract.json", json.dumps(weakened))
        report = self.run_verify()
        self.assertEqual(report["verdict"], "fail")
        self.assertEqual(len(report["criteria"]), 3)
        self.assertEqual(report["contract"]["integrity"]["status"], "fail")
        self.assertTrue(report["contract"]["integrity"]["working_tree_differs"])

    def test_contract_must_exist_at_base(self):
        self.write("new-contract.json", contract_text())
        with self.assertRaises(VerifyError) as ctx:
            verify(self.root, self.root / "new-contract.json", base="base")
        self.assertIn("does not exist at base revision", str(ctx.exception))

    def test_without_base_is_incomplete(self):
        self.write("src/app.py", "print('ok')\n")
        report = self.run_verify(base=None)
        self.assertEqual(report["verdict"], "incomplete")
        self.assertIsNone(report["scope"])
        self.assertIn("Not checked", render_markdown(report))

    def test_without_base_failures_still_fail(self):
        report = self.run_verify(base=None)
        self.assertEqual(report["verdict"], "fail")

    def test_markdown_contains_disclaimer_and_failure_detail(self):
        self.write("src/app.py", "print('not ok')\n")
        markdown = render_markdown(self.run_verify())
        self.assertIn("**Verdict: FAIL**", markdown)
        self.assertIn("does not prove the software is correct", markdown)
        self.assertIn("### AC-2: module runs", markdown)
        self.assertNotIn(str(self.root), markdown)


class HandoffTests(TempRepoCase):
    def setUp(self):
        super().setUp()
        self.init_repo({"contract.json": contract_text(acceptance_criteria=CRITERIA)})
        self.contract = parse((self.root / "contract.json").read_text())

    def report(self):
        return verify(self.root, self.root / "contract.json", base="base")

    def test_next_action_priorities(self):
        self.write("src/app.py", "print('ok')\n")
        self.assertIn("Request independent review from human:test-reviewer", next_action(self.report()))

        self.write("src/app.py", "print('nope')\n")
        self.assertIn("Fix the failing criteria (AC-2)", next_action(self.report()))

        self.write("outside.txt", "x")
        self.assertIn("Revert the out-of-scope changes (outside.txt)", next_action(self.report()))

        self.write("contract.json", contract_text(title="edited"))
        self.assertIn("Restore the contract", next_action(self.report()))

        self.write("src/creds.py", "KEY = '" + "AKIA" + "ABCDEFGHIJKLMNOP" + "'\n")
        action = next_action(self.report())
        self.assertTrue(action.startswith("STOP."))
        self.assertIn("src/creds.py", action)

    def test_incomplete_next_action(self):
        self.write("src/app.py", "print('ok')\n")
        report = verify(self.root, self.root / "contract.json", base=None)
        self.assertIn("--base", next_action(report))

    def test_handoff_contains_required_sections(self):
        self.write("src/app.py", "print('nope')\n")
        notes = validate_notes({"completed": ["Wrote src/app.py"], "risks": ["Output format may change"]})
        text = render_handoff(self.contract, self.report(), notes)
        for heading in ["Repository identity", "Current assignment", "Verification status",
                        "Completed work", "Outstanding issues", "Next recommended action"]:
            self.assertIn(f"## {heading}", text)
        self.assertIn("Wrote src/app.py", text)
        self.assertIn("AC-2 is FAIL", text)
        self.assertIn("Output format may change", text)

    def test_notes_validation(self):
        self.assertEqual(validate_notes({})["completed"], [])
        for bad in [[], {"completed": "text"}, {"completed": [""]}, {"todo": []}]:
            with self.subTest(bad=bad):
                with self.assertRaises(NotesError):
                    validate_notes(bad)

    def test_review_lists_changed_files(self):
        self.write("src/app.py", "print('ok')\n")
        text = render_review(self.contract, self.report())
        self.assertIn("- [ ] `src/app.py`", text)
        self.assertIn("must not be the writer", text)
