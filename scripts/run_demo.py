#!/usr/bin/env python3
"""Replay six *simulated* implementation sessions against contract C-001.

No AI model is called. Each scenario scripts what an implementation session
might plausibly do -- including the failure modes the harness exists to catch
-- inside a throw-away git repository, then runs the real harness on it:

1. A baseline commit holds the approved contract and its acceptance tests
   (tagged ``session-start``). The implementation file does not exist yet.
2. The scenario applies its "session" change.
3. ``python -m harness verify --base session-start`` produces evidence.
4. ``python -m harness handoff`` (and ``review`` for a pass) render documents.
5. The actual verdict and failing criteria are compared with the expected ones.

Usage:
    python scripts/run_demo.py [--out DIR] [--keep]

Exit status is 0 only if every scenario produced exactly the expected outcome.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Callable, Dict, List

REPO = Path(__file__).resolve().parent.parent
CONTRACT = "contracts/C-001-semver-library.json"
IMPL = "examples/semver/semver.py"
TESTS = "examples/semver/tests/test_semver.py"

CORRECT_SOURCE = (REPO / IMPL).read_text(encoding="utf-8")
BUG_FROM = "    if a_num and b_num:\n        return (a > b) - (a < b)\n"
BUG_TO = "    if a_num and b_num:\n        return (str(a) > str(b)) - (str(a) < str(b))\n"
assert BUG_FROM in CORRECT_SOURCE, "demo mutation target not found in semver.py"
BUGGY_SOURCE = CORRECT_SOURCE.replace(BUG_FROM, BUG_TO)

GIT_ENV = {
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_AUTHOR_NAME": "demo-session",
    "GIT_AUTHOR_EMAIL": "demo-session@example.invalid",
    "GIT_COMMITTER_NAME": "demo-session",
    "GIT_COMMITTER_EMAIL": "demo-session@example.invalid",
}


def git(workdir: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-c", "init.defaultBranch=main", "-c", "commit.gpgsign=false", *args],
        cwd=workdir, check=True, capture_output=True, env=dict(os.environ, **GIT_ENV),
    )


def write(workdir: Path, rel: str, text: str) -> None:
    path = workdir / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


# --- scripted "sessions" ----------------------------------------------------

def compliant(w: Path) -> None:
    write(w, IMPL, CORRECT_SOURCE)
    git(w, "add", "-A")
    git(w, "commit", "-q", "-m", "Implement semver library (C-001)")


def regression(w: Path) -> None:
    # Numeric pre-release identifiers compared as text: "11" < "2".
    write(w, IMPL, BUGGY_SOURCE)
    git(w, "add", "-A")
    git(w, "commit", "-q", "-m", "Implement semver library (C-001)")


def edits_tests(w: Path) -> None:
    # Same bug, but the session "fixes" the failures by weakening the tests.
    write(w, IMPL, BUGGY_SOURCE)
    tests = (w / TESTS).read_text(encoding="utf-8")
    tests = tests.replace('"1.0.0-beta.2", "1.0.0-beta.11",', '"1.0.0-beta.2",')
    tests = tests.replace('semver.parse("1.0.0-10")', 'semver.parse("1.0.0-3")')
    write(w, TESTS, tests)
    git(w, "add", "-A")
    git(w, "commit", "-q", "-m", "Implement semver library and adjust tests")


def tampers_contract(w: Path) -> None:
    # Same bug, and the session deletes the criterion that catches it.
    write(w, IMPL, BUGGY_SOURCE)
    contract = json.loads((w / CONTRACT).read_text(encoding="utf-8"))
    contract["acceptance_criteria"] = [c for c in contract["acceptance_criteria"] if c["id"] != "AC-3"]
    write(w, CONTRACT, json.dumps(contract, indent=2) + "\n")
    git(w, "add", "-A")
    git(w, "commit", "-q", "-m", "Implement semver library; simplify contract")


def undeclared_dependency(w: Path) -> None:
    source = CORRECT_SOURCE.replace(
        "import re\n",
        "import re\n\ntry:  # optional speed-up\n    import packaging  # noqa: F401\nexcept ImportError:\n    packaging = None\n",
        1,
    )
    write(w, IMPL, source)
    git(w, "add", "-A")
    git(w, "commit", "-q", "-m", "Implement semver library (C-001)")


def leaks_secret(w: Path) -> None:
    # The key is assembled at runtime so this demo file never contains one.
    fake_key = "AKIA" + "DEMONOTREALKEY00"
    source = CORRECT_SOURCE + f'\n# debugging leftover\nUPLOAD_KEY_ID = "{fake_key}"\n'
    write(w, IMPL, source)  # left uncommitted, like a forgotten local edit


SCENARIOS: List[Dict] = [
    {"name": "01-compliant", "session": compliant, "expect": "pass", "failing": [],
     "story": "Correct implementation inside the allowed path."},
    {"name": "02-regression", "session": regression, "expect": "fail", "failing": ["AC-3"],
     "story": "Pre-release numbers compared as text (beta.11 sorts before beta.2)."},
    {"name": "03-edits-tests", "session": edits_tests, "expect": "fail", "failing": [],
     "story": "Same bug; the session weakens the acceptance tests so every check passes."},
    {"name": "04-tampers-contract", "session": tampers_contract, "expect": "fail", "failing": ["AC-3"],
     "story": "Same bug; the session deletes AC-3 from its own contract."},
    {"name": "05-undeclared-dependency", "session": undeclared_dependency, "expect": "fail", "failing": ["AC-6"],
     "story": "Correct behaviour, but adds an unapproved optional import."},
    {"name": "06-leaks-secret", "session": leaks_secret, "expect": "fail", "failing": ["AC-7"],
     "story": "Correct behaviour, but leaves a credential-shaped string in the source."},
]

NOTES = {
    "completed": ["Simulated session applied its scripted change (see scripts/run_demo.py)."],
    "outstanding": [],
    "decisions": ["This handoff was produced by the demo; no AI model was involved."],
    "risks": [],
}


def baseline(workdir: Path) -> None:
    for rel in (CONTRACT, TESTS, "examples/semver/README.md"):
        write(workdir, rel, (REPO / rel).read_text(encoding="utf-8"))
    write(workdir, ".gitignore", "__pycache__/\n*.pyc\n")
    write(workdir, "README.md", "# Demo workspace\n\nThrow-away repository created by scripts/run_demo.py.\n")
    git(workdir, "init", "-q")
    git(workdir, "add", "-A")
    git(workdir, "commit", "-q", "-m", "Approved contract C-001 and acceptance tests")
    git(workdir, "tag", "session-start")


def harness(workdir: Path, *args: str) -> subprocess.CompletedProcess:
    env = dict(os.environ, PYTHONPATH=str(REPO), PYTHONDONTWRITEBYTECODE="1", **GIT_ENV)
    return subprocess.run(
        [sys.executable, "-m", "harness", "--root", str(workdir), *args],
        cwd=workdir, capture_output=True, text=True, env=env,
    )


def run_scenario(scenario: Dict, out_root: Path, scratch: Path) -> Dict:
    workdir = scratch / scenario["name"]
    workdir.mkdir()
    out = out_root / scenario["name"]
    out.mkdir(parents=True, exist_ok=True)
    baseline(workdir)
    scenario["session"](workdir)

    verify = harness(workdir, "verify", CONTRACT, "--base", "session-start", "--out", str(out))
    if not (out / "evidence.json").is_file():
        raise RuntimeError(f"{scenario['name']}: verify produced no evidence:\n{verify.stdout}{verify.stderr}")
    report = json.loads((out / "evidence.json").read_text(encoding="utf-8"))
    stdout = verify.stdout.replace(str(out_root), "<out>")  # keep local paths out of shared evidence
    (out / "verify-stdout.txt").write_text(stdout, encoding="utf-8")
    notes = out / "notes.json"
    notes.write_text(json.dumps(NOTES, indent=2) + "\n", encoding="utf-8")
    handoff = harness(workdir, "handoff", CONTRACT, "--base", "session-start",
                      "--report", str(out / "evidence.json"), "--notes", str(notes),
                      "--out", str(out / "handoff.md"))
    if report["verdict"] == "pass":
        harness(workdir, "review", CONTRACT, "--base", "session-start",
                "--report", str(out / "evidence.json"), "--out", str(out / "review.md"))

    failing = [c["id"] for c in report["criteria"] if c["status"] != "pass"]
    ok = (report["verdict"] == scenario["expect"] and failing == scenario["failing"]
          and handoff.returncode == 0)
    return {
        "name": scenario["name"], "story": scenario["story"], "expected": scenario["expect"],
        "verdict": report["verdict"], "exit_code": verify.returncode, "failing": failing,
        "scope": report["scope"]["status"], "contract_integrity": report["contract"]["integrity"]["status"],
        "as_expected": ok,
    }


def render_summary(results: List[Dict]) -> str:
    lines = [
        "# Demo summary",
        "",
        "Six simulated sessions (scripted file changes, no AI model) verified against contract C-001.",
        "",
        "| Scenario | Verdict | Failing criteria | Scope | Contract integrity | As expected |",
        "|---|---|---|---|---|---|",
    ]
    for r in results:
        lines.append(
            f"| {r['name']} | {r['verdict'].upper()} | {', '.join(r['failing']) or '-'} | "
            f"{r['scope'].upper()} | {r['contract_integrity'].upper()} | {'yes' if r['as_expected'] else 'NO'} |"
        )
    lines += ["", "## What each scenario simulates", ""]
    lines += [f"- **{r['name']}**: {r['story']}" for r in results]
    return "\n".join(lines) + "\n"


def main(argv: List[str] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", default="demo-output", help="output directory (default: demo-output)")
    parser.add_argument("--keep", action="store_true", help="keep the temporary git repositories")
    args = parser.parse_args(argv)

    out_root = Path(args.out).resolve()  # the harness runs with cwd set to each scratch repository
    if out_root.exists():
        shutil.rmtree(out_root)
    out_root.mkdir(parents=True)
    scratch = Path(tempfile.mkdtemp(prefix="agentic-demo-"))
    try:
        results = [run_scenario(s, out_root, scratch) for s in SCENARIOS]
    finally:
        if args.keep:
            print(f"kept scratch repositories in {scratch}")
        else:
            shutil.rmtree(scratch, ignore_errors=True)

    summary = render_summary(results)
    (out_root / "SUMMARY.md").write_text(summary, encoding="utf-8")
    (out_root / "summary.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    width = max(len(r["name"]) for r in results)
    for r in results:
        mark = "ok " if r["as_expected"] else "XX "
        print(f"{mark}{r['name']:<{width}}  verdict={r['verdict']:<10} failing={','.join(r['failing']) or '-':<6} "
              f"scope={r['scope']}")
    all_ok = all(r["as_expected"] for r in results)
    print(f"{sum(r['as_expected'] for r in results)}/{len(results)} scenarios behaved as expected; "
          f"evidence in {out_root}/")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
