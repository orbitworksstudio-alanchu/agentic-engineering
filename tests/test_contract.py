import json
import unittest

from helpers import REPO, contract_dict, contract_text

from harness.contract import ContractError, parse, validate


def problems_for(**overrides):
    return validate(contract_dict(**overrides))


class ValidContractTests(unittest.TestCase):
    def test_base_contract_is_valid(self):
        self.assertEqual(validate(contract_dict()), [])

    def test_parse_returns_normalized_contract(self):
        contract = parse(contract_text(scope={"allowed_paths": ["./src//**"]}))
        self.assertEqual(contract.allowed_paths, ("src/**",))
        self.assertEqual(contract.forbidden_paths, ())
        self.assertEqual(len(contract.sha256), 64)

    def test_hash_changes_with_content(self):
        self.assertNotEqual(parse(contract_text()).sha256, parse(contract_text(title="Other")).sha256)

    def test_repository_contracts_are_valid(self):
        paths = sorted((REPO / "contracts").glob("*.json"))
        self.assertGreaterEqual(len(paths), 2)
        for path in paths:
            with self.subTest(contract=path.name):
                parse(path.read_text(encoding="utf-8"))


class InvalidContractTests(unittest.TestCase):
    def assertProblem(self, problems, fragment):
        self.assertTrue(any(fragment in p for p in problems), f"{fragment!r} not in {problems}")

    def test_not_an_object(self):
        self.assertEqual(validate([]), ["contract must be a JSON object"])

    def test_invalid_json(self):
        with self.assertRaises(ContractError) as ctx:
            parse("{not json")
        self.assertIn("invalid JSON", ctx.exception.problems[0])

    def test_collects_all_problems(self):
        problems = validate({"schema_version": 2})
        self.assertGreaterEqual(len(problems), 6)

    def test_unknown_top_level_key(self):
        self.assertProblem(problems_for(acceptence_criteria=[]), "unknown top-level keys: acceptence_criteria")

    def test_bad_id(self):
        self.assertProblem(problems_for(id="contract-1"), "id must look like")

    def test_writer_cannot_review_own_work(self):
        roles = {"writer": "human:alex", "reviewer": "human:alex"}
        self.assertProblem(problems_for(roles=roles), "must differ")

    def test_reviewer_must_be_human(self):
        roles = {"writer": "agent:a", "reviewer": "agent:b"}
        self.assertProblem(problems_for(roles=roles), "reviewer must be a human")

    def test_malformed_role(self):
        self.assertProblem(problems_for(roles={"writer": "alex", "reviewer": "human:b"}), "roles.writer")

    def test_scope_cannot_escape_repository(self):
        for pattern in ["/etc/**", "../other/**", ""]:
            with self.subTest(pattern=pattern):
                problems = problems_for(scope={"allowed_paths": [pattern]})
                self.assertTrue(problems)

    def test_empty_allowed_paths(self):
        self.assertProblem(problems_for(scope={"allowed_paths": []}), "scope.allowed_paths")

    def test_command_must_be_permitted(self):
        criteria = [{"id": "AC-1", "description": "d",
                     "check": {"type": "command", "argv": ["curl", "https://example.com"]}}]
        self.assertProblem(problems_for(acceptance_criteria=criteria), "'curl' is not in permissions.allowed_commands")

    def test_python_token_maps_to_python_permission(self):
        criteria = [{"id": "AC-1", "description": "d", "check": {"type": "command", "argv": ["{python}", "-V"]}}]
        self.assertEqual(problems_for(acceptance_criteria=criteria), [])
        self.assertProblem(
            problems_for(acceptance_criteria=criteria, permissions={"allowed_commands": ["git"]}),
            "'python' is not in",
        )

    def test_command_option_types(self):
        bad_checks = [
            ({"type": "command", "argv": []}, "argv"),
            ({"type": "command", "argv": ["python"], "timeout_s": 0}, "timeout_s"),
            ({"type": "command", "argv": ["python"], "timeout_s": True}, "timeout_s"),
            ({"type": "command", "argv": ["python"], "expect_exit": "0"}, "expect_exit"),
            ({"type": "command", "argv": ["python"], "expect_output_regex": "("}, "expect_output_regex is invalid"),
            ({"type": "command", "argv": ["python"], "shell": True}, "unknown keys: shell"),
            ({"type": "teleport"}, "type must be one of"),
            ({"type": "file_exists", "path": "../x"}, "'..'"),
            ({"type": "secret_scan", "paths": []}, "paths"),
            ({"type": "python_imports", "paths": ["**"], "allowed": ["os.path"]}, "invalid module names"),
        ]
        for check, fragment in bad_checks:
            with self.subTest(check=check):
                criteria = [{"id": "AC-1", "description": "d", "check": check}]
                self.assertProblem(problems_for(acceptance_criteria=criteria), fragment)

    def test_duplicate_and_malformed_criterion_ids(self):
        criterion = {"id": "AC-1", "description": "d", "check": {"type": "file_exists", "path": "a"}}
        self.assertProblem(problems_for(acceptance_criteria=[criterion, criterion]), "duplicate criterion id AC-1")
        bad = dict(criterion, id="1")
        self.assertProblem(problems_for(acceptance_criteria=[bad]), "id must look like 'AC-1'")

    def test_requires_at_least_one_criterion(self):
        self.assertProblem(problems_for(acceptance_criteria=[]), "acceptance_criteria must be a non-empty list")

    def test_parse_raises_with_all_problems(self):
        with self.assertRaises(ContractError) as ctx:
            parse(json.dumps(contract_dict(id="x", title="")))
        self.assertEqual(len(ctx.exception.problems), 2)


if __name__ == "__main__":
    unittest.main()
