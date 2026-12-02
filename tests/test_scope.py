from helpers import TempRepoCase, contract_text

from harness.contract import parse
from harness.scope import GitError, changed_files, check_scope, read_at_revision, repository_identity


class ChangedFilesTests(TempRepoCase):
    def setUp(self):
        super().setUp()
        self.init_repo({
            ".gitignore": "*.log\n",
            "src/app.py": "print('v1')\n",
            "src/old.py": "x = 1\n",
            "README.md": "readme\n",
        })

    def test_no_changes(self):
        self.assertEqual(changed_files(self.root, "base"), [])

    def test_committed_staged_unstaged_and_untracked(self):
        self.write("src/app.py", "print('v2')\n")
        self.commit_all()
        self.write("src/staged.py", "s = 1\n")
        self.git("add", "src/staged.py")
        self.write("README.md", "edited\n")
        self.write("src/new.py", "n = 1\n")
        self.write("debug.log", "ignored\n")
        self.assertEqual(
            changed_files(self.root, "base"),
            ["README.md", "src/app.py", "src/new.py", "src/staged.py"],
        )

    def test_rename_reports_both_paths(self):
        self.git("mv", "src/old.py", "src/renamed.py")
        self.commit_all()
        self.assertEqual(changed_files(self.root, "base"), ["src/old.py", "src/renamed.py"])

    def test_deletion_is_a_change(self):
        (self.root / "README.md").unlink()
        self.assertEqual(changed_files(self.root, "base"), ["README.md"])

    def test_unknown_base(self):
        with self.assertRaises(GitError) as ctx:
            changed_files(self.root, "does-not-exist")
        self.assertIn("does not exist", str(ctx.exception))

    def test_not_a_repository(self):
        import tempfile
        with tempfile.TemporaryDirectory() as other:
            with self.assertRaises(GitError):
                changed_files(other, "HEAD")

    def test_read_at_revision(self):
        self.write("src/app.py", "print('v2')\n")
        self.assertEqual(read_at_revision(self.root, "base", "src/app.py"), "print('v1')\n")
        self.assertIsNone(read_at_revision(self.root, "base", "missing.py"))

    def test_repository_identity(self):
        identity = repository_identity(self.root)
        self.assertEqual(identity["branch"], "main")
        self.assertEqual(len(identity["head"]), 40)
        self.assertFalse(identity["dirty"])
        self.write("x.txt", "x")
        self.assertTrue(repository_identity(self.root)["dirty"])


class CheckScopeTests(TempRepoCase):
    def test_allowed_forbidden_and_outside(self):
        contract = parse(contract_text())
        result = check_scope(contract, ["src/app.py", "src/locked/key.py", "README.md", "contract.json"])
        self.assertEqual(result.status, "fail")
        reasons = {v["path"]: v["reason"] for v in result.violations}
        self.assertEqual(set(reasons), {"src/locked/key.py", "README.md", "contract.json"})
        self.assertIn("forbidden", reasons["src/locked/key.py"])
        self.assertIn("outside", reasons["README.md"])

    def test_all_within_scope(self):
        result = check_scope(parse(contract_text()), ["src/app.py", "src/pkg/mod.py"])
        self.assertEqual((result.status, result.violations), ("pass", []))
