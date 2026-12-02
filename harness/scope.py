"""Change-set discovery (via git) and scope enforcement.

The change set is everything that differs between a base revision and the
current working tree: committed, staged, unstaged and untracked (non-ignored)
files. Renames are reported as a deletion plus an addition so that *both*
paths are checked against the contract.
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence

from .contract import Contract
from .paths import first_match, normalize_path


class GitError(RuntimeError):
    """A git command failed or the directory is not a usable repository."""


def git(root: Path, *args: str) -> str:
    try:
        proc = subprocess.run(
            ["git", "-C", str(root), *args],
            capture_output=True, text=True, check=False,
        )
    except FileNotFoundError:
        raise GitError("git is not installed or not on PATH") from None
    if proc.returncode != 0:
        message = proc.stderr.strip() or proc.stdout.strip() or f"exit code {proc.returncode}"
        raise GitError(f"git {' '.join(args)}: {message}")
    return proc.stdout


def resolve_commit(root: Path, ref: str) -> str:
    try:
        return git(root, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}").strip()
    except GitError:
        raise GitError(f"revision {ref!r} does not exist in {Path(root).name}") from None


def changed_files(root: Path, base: str) -> List[str]:
    """Paths changed relative to ``base`` in the working tree, sorted and unique."""
    base_commit = resolve_commit(root, base)
    tracked = git(root, "diff", "--name-only", "--no-renames", "-z", base_commit, "--")
    untracked = git(root, "ls-files", "--others", "--exclude-standard", "-z")
    names = {n for n in (tracked + untracked).split("\0") if n}
    return sorted(normalize_path(n) for n in names)


def read_at_revision(root: Path, ref: str, path: str) -> Optional[str]:
    """Return the text of ``path`` at ``ref``, or None if it does not exist there."""
    try:
        return git(root, "show", f"{resolve_commit(root, ref)}:{normalize_path(path)}")
    except GitError:
        return None


def repository_identity(root: Path) -> Dict[str, object]:
    """HEAD commit, branch and dirty flag; empty values outside a git repository."""
    try:
        head = git(root, "rev-parse", "HEAD").strip()
        branch = git(root, "rev-parse", "--abbrev-ref", "HEAD").strip()
        dirty = bool(git(root, "status", "--porcelain").strip())
    except GitError:
        return {"head": None, "branch": None, "dirty": None}
    return {"head": head, "branch": branch, "dirty": dirty}


@dataclass
class ScopeResult:
    status: str  # "pass" | "fail"
    changed: List[str]
    violations: List[Dict[str, str]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, object]:
        return {"status": self.status, "changed": self.changed, "violations": self.violations}


def check_scope(contract: Contract, changed: Sequence[str]) -> ScopeResult:
    """Forbidden patterns win over allowed ones; anything not allowed is a violation."""
    violations = []
    for path in changed:
        forbidden = first_match(path, contract.forbidden_paths)
        if forbidden:
            violations.append({"path": path, "reason": f"matches forbidden pattern '{forbidden}'"})
        elif not first_match(path, contract.allowed_paths):
            violations.append({"path": path, "reason": "outside scope.allowed_paths"})
    return ScopeResult("fail" if violations else "pass", list(changed), violations)
