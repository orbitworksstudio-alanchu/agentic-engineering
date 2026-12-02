"""Shared fixtures: hermetic temporary git repositories and contract builders."""

from __future__ import annotations

import copy
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import Any, Dict

REPO = Path(__file__).resolve().parent.parent

GIT_ENV = {
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_AUTHOR_NAME": "test",
    "GIT_AUTHOR_EMAIL": "test@example.invalid",
    "GIT_COMMITTER_NAME": "test",
    "GIT_COMMITTER_EMAIL": "test@example.invalid",
}

BASE_CONTRACT: Dict[str, Any] = {
    "schema_version": 1,
    "id": "C-100",
    "title": "Test contract",
    "objective": "Exercise the harness in tests.",
    "roles": {"writer": "agent:test-writer", "reviewer": "human:test-reviewer"},
    "scope": {"allowed_paths": ["src/**"], "forbidden_paths": ["src/locked/**", "contract.json"]},
    "permissions": {"allowed_commands": ["python"]},
    "acceptance_criteria": [
        {"id": "AC-1", "description": "module exists", "check": {"type": "file_exists", "path": "src/app.py"}},
    ],
}


def contract_dict(**overrides: Any) -> Dict[str, Any]:
    data = copy.deepcopy(BASE_CONTRACT)
    data.update(overrides)
    return data


def contract_text(**overrides: Any) -> str:
    return json.dumps(contract_dict(**overrides), indent=2) + "\n"


class TempRepoCase(unittest.TestCase):
    """Creates a fresh git repository per test, isolated from user git config."""

    def setUp(self) -> None:
        self.root = Path(tempfile.mkdtemp(prefix="harness-test-")).resolve()
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self._saved_env = {k: os.environ.get(k) for k in GIT_ENV}
        os.environ.update(GIT_ENV)
        self.addCleanup(self._restore_env)

    def _restore_env(self) -> None:
        for key, value in self._saved_env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value

    def git(self, *args: str) -> str:
        proc = subprocess.run(
            ["git", "-c", "init.defaultBranch=main", "-c", "commit.gpgsign=false", *args],
            cwd=self.root, capture_output=True, text=True, check=True,
        )
        return proc.stdout

    def write(self, rel: str, text: str) -> Path:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def init_repo(self, files: Dict[str, str], tag: str = "base") -> None:
        for rel, text in files.items():
            self.write(rel, text)
        self.git("init", "-q")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "baseline")
        self.git("tag", tag)

    def commit_all(self, message: str = "change") -> None:
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)
