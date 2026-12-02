"""Execution of acceptance-criterion checks.

Each check returns a CheckResult with status ``pass``, ``fail`` (the check ran
and the expectation did not hold) or ``error`` (the check could not run, e.g. a
timeout or a missing program). Only ``pass`` counts towards a passing verdict.
"""

from __future__ import annotations

import ast
import hashlib
import os
import re
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List

from . import secrets
from .contract import PYTHON_TOKEN, Criterion
from .paths import normalize_path

OUTPUT_TAIL_LINES = 30
OUTPUT_TAIL_CHARS = 3000


@dataclass
class CheckResult:
    id: str
    description: str
    type: str
    status: str
    duration_s: float
    detail: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "description": self.description,
            "type": self.type,
            "status": self.status,
            "duration_s": self.duration_s,
            "detail": self.detail,
        }


def sanitize(text: str, root: Path) -> str:
    """Replace machine-specific paths so evidence can be shared safely."""
    replacements = sorted(
        {
            str(root): "<repo>",
            os.path.realpath(str(root)): "<repo>",
            sys.executable: PYTHON_TOKEN,
            os.path.expanduser("~"): "~",
        }.items(),
        key=lambda item: len(item[0]),
        reverse=True,
    )
    for old, new in replacements:
        if old and old not in ("/", "~"):
            text = text.replace(old, new)
    return text


def _tail(text: str) -> str:
    lines = text.splitlines()[-OUTPUT_TAIL_LINES:]
    return "\n".join(lines)[-OUTPUT_TAIL_CHARS:]


def _sha256(data: str) -> str:
    return hashlib.sha256(data.encode("utf-8", errors="replace")).hexdigest()


def _run_command(check: Dict[str, Any], root: Path, python: str) -> Dict[str, Any]:
    argv = [python if arg == PYTHON_TOKEN else arg for arg in check["argv"]]
    timeout = check.get("timeout_s", 300)
    expect_exit = check.get("expect_exit", 0)
    regex = check.get("expect_output_regex")
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    detail: Dict[str, Any] = {"argv": list(check["argv"]), "expected_exit": expect_exit}
    try:
        proc = subprocess.run(
            argv, cwd=str(root), capture_output=True, text=True,
            timeout=timeout, env=env, check=False,
        )
    except FileNotFoundError:
        detail["error"] = f"program not found: {check['argv'][0]}"
        return {"status": "error", "detail": detail}
    except subprocess.TimeoutExpired as exc:
        partial = exc.stdout or ""
        if isinstance(partial, bytes):
            partial = partial.decode("utf-8", errors="replace")
        detail["error"] = f"timed out after {timeout}s"
        detail["output_tail"] = sanitize(_tail(partial), root)
        return {"status": "error", "detail": detail}

    combined = proc.stdout + ("\n" if proc.stdout and proc.stderr else "") + proc.stderr
    detail.update(
        exit_code=proc.returncode,
        stdout_sha256=_sha256(proc.stdout),
        stderr_sha256=_sha256(proc.stderr),
        output_tail=sanitize(_tail(combined), root),
    )
    ok = proc.returncode == expect_exit
    if regex is not None:
        matched = re.search(regex, combined, re.MULTILINE) is not None
        detail["expect_output_regex"] = regex
        detail["output_regex_matched"] = matched
        ok = ok and matched
    return {"status": "pass" if ok else "fail", "detail": detail}


def _file_exists(check: Dict[str, Any], root: Path) -> Dict[str, Any]:
    path = normalize_path(check["path"])
    exists = (root / path).is_file()
    return {"status": "pass" if exists else "fail", "detail": {"path": path, "exists": exists}}


def _secret_scan(check: Dict[str, Any], root: Path) -> Dict[str, Any]:
    result = secrets.scan(root, check["paths"])
    result["paths"] = list(check["paths"])
    return {"status": "fail" if result["findings"] else "pass", "detail": result}


def _imported_modules(tree: ast.AST) -> List[tuple]:
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                found.append((alias.name.split(".")[0], node.lineno))
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            found.append((node.module.split(".")[0], node.lineno))
    return found


def _python_imports(check: Dict[str, Any], root: Path) -> Dict[str, Any]:
    allowed = set(check["allowed"])
    violations, errors, checked = [], [], 0
    for rel in secrets.iter_files(root, check["paths"]):
        if not rel.endswith(".py"):
            continue
        checked += 1
        try:
            tree = ast.parse((root / rel).read_text(encoding="utf-8"), filename=rel)
        except (SyntaxError, UnicodeDecodeError) as exc:
            errors.append({"path": rel, "error": type(exc).__name__})
            continue
        for module, line in _imported_modules(tree):
            if module not in allowed:
                violations.append({"path": rel, "line": line, "module": module})
    detail = {"files_checked": checked, "allowed": sorted(allowed), "violations": violations, "errors": errors}
    if errors:
        return {"status": "error", "detail": detail}
    if checked == 0:
        detail["error"] = "no Python files matched; nothing was verified"
        return {"status": "error", "detail": detail}
    return {"status": "fail" if violations else "pass", "detail": detail}


def run_criterion(criterion: Criterion, root: Path, python: str = sys.executable) -> CheckResult:
    root = Path(root)
    started = time.monotonic()
    if criterion.type == "command":
        outcome = _run_command(criterion.check, root, python)
    elif criterion.type == "file_exists":
        outcome = _file_exists(criterion.check, root)
    elif criterion.type == "secret_scan":
        outcome = _secret_scan(criterion.check, root)
    elif criterion.type == "python_imports":
        outcome = _python_imports(criterion.check, root)
    else:  # validated contracts never reach this branch
        outcome = {"status": "error", "detail": {"error": f"unknown check type {criterion.type}"}}
    return CheckResult(
        id=criterion.id,
        description=criterion.description,
        type=criterion.type,
        status=outcome["status"],
        duration_s=round(time.monotonic() - started, 3),
        detail=outcome["detail"],
    )
