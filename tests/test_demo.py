import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from helpers import GIT_ENV, REPO


class DemoTests(unittest.TestCase):
    """The end-to-end demo is part of the test suite, not just documentation."""

    def test_all_scenarios_behave_as_expected(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            proc = subprocess.run(
                [sys.executable, str(REPO / "scripts" / "run_demo.py"), "--out", str(out)],
                capture_output=True, text=True, env=dict(os.environ, **GIT_ENV), cwd=tmp,
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            summary = json.loads((out / "summary.json").read_text())
            verdicts = {r["name"]: r["verdict"] for r in summary}
            self.assertEqual(verdicts["01-compliant"], "pass")
            self.assertEqual(sum(v == "fail" for v in verdicts.values()), 5)
            self.assertTrue((out / "01-compliant" / "review.md").is_file())
            for name in verdicts:
                self.assertTrue((out / name / "handoff.md").is_file())


if __name__ == "__main__":
    unittest.main()
