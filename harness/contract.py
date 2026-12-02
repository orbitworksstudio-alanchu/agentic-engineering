"""Implementation contracts: loading and strict validation.

A contract is a JSON document written (and approved by a human) *before* an
implementation session starts. It fixes the objective, the writer and the
independent reviewer, the paths the writer may change, the commands that
verification may run, and the acceptance criteria that decide the outcome.

Validation collects every problem instead of stopping at the first one, so a
contract author can fix them all in one pass.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from typing import Any, Dict, List, Tuple

from .paths import PathError, normalize_path, normalize_pattern

SCHEMA_VERSION = 1
PYTHON_TOKEN = "{python}"
CHECK_TYPES = ("command", "file_exists", "secret_scan", "python_imports")

_CONTRACT_ID = re.compile(r"^[A-Z]{1,5}-\d{1,4}$")
_CRITERION_ID = re.compile(r"^AC-\d{1,3}$")
_ROLE = re.compile(r"^(agent|human):[A-Za-z0-9._-]{1,64}$")
_MODULE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

_TOP_LEVEL_KEYS = {
    "schema_version", "id", "title", "objective", "context", "roles", "scope",
    "permissions", "dependencies", "acceptance_criteria", "out_of_scope",
}
_CHECK_KEYS = {
    "command": {"type", "argv", "timeout_s", "expect_exit", "expect_output_regex"},
    "file_exists": {"type", "path"},
    "secret_scan": {"type", "paths"},
    "python_imports": {"type", "paths", "allowed"},
}


class ContractError(ValueError):
    """The contract is malformed. ``problems`` lists every issue found."""

    def __init__(self, problems: List[str]):
        self.problems = list(problems)
        super().__init__("; ".join(self.problems))


@dataclass(frozen=True)
class Criterion:
    id: str
    description: str
    check: Dict[str, Any]

    @property
    def type(self) -> str:
        return self.check["type"]


@dataclass(frozen=True)
class Contract:
    id: str
    title: str
    objective: str
    writer: str
    reviewer: str
    allowed_paths: Tuple[str, ...]
    forbidden_paths: Tuple[str, ...]
    allowed_commands: Tuple[str, ...]
    criteria: Tuple[Criterion, ...]
    context: Tuple[str, ...]
    out_of_scope: Tuple[str, ...]
    sha256: str


def _nonempty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _str_list(value: Any, allow_empty: bool = False) -> bool:
    return (
        isinstance(value, list)
        and (allow_empty or bool(value))
        and all(_nonempty_str(item) for item in value)
    )


def _check_patterns(values: Any, where: str, problems: List[str], allow_empty: bool = False) -> None:
    if not _str_list(values, allow_empty=allow_empty):
        qualifier = "a list" if allow_empty else "a non-empty list"
        problems.append(f"{where} must be {qualifier} of strings")
        return
    for value in values:
        try:
            normalize_pattern(value)
        except PathError as exc:
            problems.append(f"{where}: {exc}")


def _validate_check(cid: str, check: Any, allowed_commands: List[str], problems: List[str]) -> None:
    where = f"{cid}.check"
    if not isinstance(check, dict):
        problems.append(f"{where} must be an object")
        return
    ctype = check.get("type")
    if ctype not in CHECK_TYPES:
        problems.append(f"{where}.type must be one of {', '.join(CHECK_TYPES)}")
        return
    unknown = sorted(set(check) - _CHECK_KEYS[ctype])
    if unknown:
        problems.append(f"{where} has unknown keys: {', '.join(unknown)}")

    if ctype == "command":
        argv = check.get("argv")
        if not _str_list(argv):
            problems.append(f"{where}.argv must be a non-empty list of strings")
        else:
            program = "python" if argv[0] == PYTHON_TOKEN else argv[0]
            if program not in allowed_commands:
                problems.append(
                    f"{where}: program {program!r} is not in permissions.allowed_commands"
                )
        timeout = check.get("timeout_s", 300)
        if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not 1 <= timeout <= 3600:
            problems.append(f"{where}.timeout_s must be a number between 1 and 3600")
        expect_exit = check.get("expect_exit", 0)
        if isinstance(expect_exit, bool) or not isinstance(expect_exit, int):
            problems.append(f"{where}.expect_exit must be an integer")
        regex = check.get("expect_output_regex")
        if regex is not None:
            if not _nonempty_str(regex):
                problems.append(f"{where}.expect_output_regex must be a non-empty string")
            else:
                try:
                    re.compile(regex)
                except re.error as exc:
                    problems.append(f"{where}.expect_output_regex is invalid: {exc}")
    elif ctype == "file_exists":
        try:
            normalize_path(check.get("path"))
        except PathError as exc:
            problems.append(f"{where}.path: {exc}")
    elif ctype == "secret_scan":
        _check_patterns(check.get("paths"), f"{where}.paths", problems)
    elif ctype == "python_imports":
        _check_patterns(check.get("paths"), f"{where}.paths", problems)
        allowed = check.get("allowed")
        if not _str_list(allowed, allow_empty=True):
            problems.append(f"{where}.allowed must be a list of module names")
        else:
            bad = [name for name in allowed if not _MODULE.match(name)]
            if bad:
                problems.append(f"{where}.allowed has invalid module names: {', '.join(bad)}")


def validate(data: Any) -> List[str]:
    """Return a list of problems with ``data``; an empty list means valid."""
    problems: List[str] = []
    if not isinstance(data, dict):
        return ["contract must be a JSON object"]

    unknown = sorted(set(data) - _TOP_LEVEL_KEYS)
    if unknown:
        problems.append(f"unknown top-level keys: {', '.join(unknown)}")
    if data.get("schema_version") != SCHEMA_VERSION:
        problems.append(f"schema_version must be {SCHEMA_VERSION}")
    if not isinstance(data.get("id"), str) or not _CONTRACT_ID.match(data["id"]):
        problems.append("id must look like 'C-001' (1-5 capitals, dash, 1-4 digits)")
    for key in ("title", "objective"):
        if not _nonempty_str(data.get(key)):
            problems.append(f"{key} must be a non-empty string")

    if "context" in data:
        if not _str_list(data["context"], allow_empty=True):
            problems.append("context must be a list of paths")
        else:
            for value in data["context"]:
                try:
                    normalize_path(value)
                except PathError as exc:
                    problems.append(f"context: {exc}")
    if "out_of_scope" in data and not _str_list(data["out_of_scope"], allow_empty=True):
        problems.append("out_of_scope must be a list of strings")

    roles = data.get("roles")
    if not isinstance(roles, dict):
        problems.append("roles must be an object with 'writer' and 'reviewer'")
    else:
        writer, reviewer = roles.get("writer"), roles.get("reviewer")
        for name, value in (("writer", writer), ("reviewer", reviewer)):
            if not isinstance(value, str) or not _ROLE.match(value):
                problems.append(f"roles.{name} must look like 'agent:name' or 'human:name'")
        if isinstance(reviewer, str) and not reviewer.startswith("human:"):
            problems.append("roles.reviewer must be a human ('human:name'): a person stays accountable")
        if writer is not None and writer == reviewer:
            problems.append("roles.writer and roles.reviewer must differ: review must be independent")

    scope = data.get("scope")
    if not isinstance(scope, dict):
        problems.append("scope must be an object with 'allowed_paths'")
    else:
        _check_patterns(scope.get("allowed_paths"), "scope.allowed_paths", problems)
        _check_patterns(scope.get("forbidden_paths", []), "scope.forbidden_paths", problems, allow_empty=True)

    permissions = data.get("permissions")
    allowed_commands: List[str] = []
    if not isinstance(permissions, dict) or not _str_list(permissions.get("allowed_commands")):
        problems.append("permissions.allowed_commands must be a non-empty list of program names")
    else:
        allowed_commands = permissions["allowed_commands"]

    dependencies = data.get("dependencies")
    if dependencies is not None and not isinstance(dependencies, dict):
        problems.append("dependencies must be an object")

    criteria = data.get("acceptance_criteria")
    if not isinstance(criteria, list) or not criteria:
        problems.append("acceptance_criteria must be a non-empty list")
    else:
        seen = set()
        for index, item in enumerate(criteria):
            if not isinstance(item, dict):
                problems.append(f"acceptance_criteria[{index}] must be an object")
                continue
            cid = item.get("id")
            if not isinstance(cid, str) or not _CRITERION_ID.match(cid):
                problems.append(f"acceptance_criteria[{index}].id must look like 'AC-1'")
                cid = f"acceptance_criteria[{index}]"
            elif cid in seen:
                problems.append(f"duplicate criterion id {cid}")
            seen.add(cid)
            if not _nonempty_str(item.get("description")):
                problems.append(f"{cid}.description must be a non-empty string")
            _validate_check(cid, item.get("check"), allowed_commands, problems)
    return problems


def parse(text: str) -> Contract:
    """Parse and validate contract JSON text. Raises ContractError."""
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ContractError([f"invalid JSON: {exc}"]) from None
    problems = validate(data)
    if problems:
        raise ContractError(problems)
    scope = data["scope"]
    return Contract(
        id=data["id"],
        title=data["title"].strip(),
        objective=data["objective"].strip(),
        writer=data["roles"]["writer"],
        reviewer=data["roles"]["reviewer"],
        allowed_paths=tuple(normalize_pattern(p) for p in scope["allowed_paths"]),
        forbidden_paths=tuple(normalize_pattern(p) for p in scope.get("forbidden_paths", [])),
        allowed_commands=tuple(data["permissions"]["allowed_commands"]),
        criteria=tuple(
            Criterion(id=c["id"], description=c["description"].strip(), check=dict(c["check"]))
            for c in data["acceptance_criteria"]
        ),
        context=tuple(normalize_path(p) for p in data.get("context", [])),
        out_of_scope=tuple(data.get("out_of_scope", [])),
        sha256=hashlib.sha256(text.encode("utf-8")).hexdigest(),
    )
