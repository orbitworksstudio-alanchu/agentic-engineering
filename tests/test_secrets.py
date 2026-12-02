"""Secret-scanner tests.

Credential-shaped strings are assembled at runtime so this file never contains
one literally (otherwise it would trip the repository's own secret scan).
"""

import json
import unittest

from helpers import TempRepoCase

from harness.secrets import scan, scan_text

AWS = "AKIA" + "ABCDEFGHIJKLMNOP"
GITHUB = "ghp" + "_" + "a1B2" * 9
PRIVATE_KEY = "-----BEGIN " + "RSA PRIVATE KEY-----"
SK = "sk-" + "ant-" + "x" * 30
ASSIGNMENT = "pass" + 'word = "' + "hunter2hunter2" + '"'


class ScanTextTests(unittest.TestCase):
    def test_detects_each_rule(self):
        cases = {
            "aws-access-key-id": f"key = {AWS}",
            "github-token": f"token: {GITHUB}",
            "private-key-block": PRIVATE_KEY,
            "sk-style-api-key": f"KEY={SK}",
            "credential-assignment": ASSIGNMENT,
        }
        for rule, line in cases.items():
            with self.subTest(rule=rule):
                self.assertIn(rule, {f.rule for f in scan_text("f.txt", line)})

    def test_reports_line_and_column(self):
        findings = scan_text("f.txt", "ok\n  " + AWS)
        self.assertEqual((findings[0].line, findings[0].column), (2, 3))

    def test_ignores_ordinary_text(self):
        benign = [
            "password = input('Password: ')",
            'token = ""',
            'password = "short"',
            "The AKIA prefix identifies AWS access keys.",
            "sk-learn is a nickname for scikit-learn",
            "-----BEGIN PUBLIC KEY-----",
        ]
        for line in benign:
            with self.subTest(line=line):
                self.assertEqual(scan_text("f.txt", line), [])


class ScanTreeTests(TempRepoCase):
    def test_findings_never_contain_the_secret(self):
        self.write("src/config.py", f'AWS_KEY = "{AWS}"\n')
        result = scan(self.root, ["**"])
        self.assertEqual(len(result["findings"]), 1)
        self.assertNotIn(AWS, json.dumps(result))
        self.assertEqual(result["findings"][0]["path"], "src/config.py")

    def test_respects_patterns(self):
        self.write("src/a.txt", AWS)
        self.write("docs/b.txt", AWS)
        result = scan(self.root, ["docs/**"])
        self.assertEqual([f["path"] for f in result["findings"]], ["docs/b.txt"])

    def test_skips_git_directory_and_reports_binary(self):
        self.write(".git/config", AWS)
        (self.root / "blob.bin").write_bytes(b"\x00\x01" + AWS.encode())
        result = scan(self.root, ["**"])
        self.assertEqual(result["findings"], [])
        self.assertEqual(result["files_skipped"], [{"path": "blob.bin", "reason": "binary"}])


if __name__ == "__main__":
    unittest.main()
