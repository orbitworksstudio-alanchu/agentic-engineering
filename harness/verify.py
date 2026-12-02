"""Verification orchestration and evidence reports.

``verify()`` answers one question: *does the current working tree satisfy the
contract?* It records how it reached the answer so that someone else can check
the reasoning without re-running anything:

* which contract text was used (and its SHA-256),
* the change set and any scope violations,
* the result of every acceptance criterion, with output hashes and a tail,
* SHA-256 hashes of every changed file (the change manifest),
* the repository identity and runtime environment.

Verdicts:

* ``pass``        every criterion passed and the scope check passed
* ``fail``        any criterion failed or errored, the scope was violated, or the
                  contract was edited during the session
* ``incomplete``  criteria passed but no base revision was given, so the scope
                  of the change was never checked

A ``pass`` means the listed checks passed. It is not proof that the software is
correct; that judgement belongs to the independent reviewer.
"""

from __future__ import annotations

import hashlib
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from . import __version__
from .checks import run_criterion
from .contract import parse
from .scope import changed_files, check_scope, read_at_revision, repository_identity, resolve_commit

DISCLAIMER = (
    "A pass verdict means the listed checks passed for this working tree. "
    "It does not prove the software is correct or complete; independent "
    "human review is still required before integration."
)


class VerifyError(RuntimeError):
    """Verification could not start (bad contract location, missing base, ...)."""


def _relative_to(path: Path, root: Path) -> Optional[str]:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return None


def load_contract_for_session(root: Path, contract_path: Path, base: Optional[str]):
    """Load the contract that governs the session.

    With a base revision, the contract is read *from the base revision*, not
    from the working tree: the writer cannot change the rules it is judged by.
    Returns (contract, integrity_dict).
    """
    rel = _relative_to(contract_path, root)
    working_text = contract_path.read_text(encoding="utf-8") if contract_path.is_file() else None

    if base is None or rel is None:
        if working_text is None:
            raise VerifyError(f"contract not found: {contract_path}")
        source = "working-tree" if rel is not None else "external-file"
        integrity = {"source": source, "path": rel or contract_path.name, "status": "not-checked"}
        return parse(working_text), integrity

    base_text = read_at_revision(root, base, rel)
    if base_text is None:
        raise VerifyError(
            f"contract {rel} does not exist at base revision {base!r}; "
            "commit the approved contract before the implementation session starts"
        )
    unchanged = working_text == base_text
    integrity = {
        "source": f"base-revision:{base}",
        "path": rel,
        "status": "pass" if unchanged else "fail",
        "working_tree_differs": not unchanged,
    }
    return parse(base_text), integrity


def change_manifest(root: Path, changed: List[str]) -> List[Dict[str, Any]]:
    manifest = []
    for rel in changed:
        full = root / rel
        if full.is_file():
            data = full.read_bytes()
            manifest.append({
                "path": rel, "state": "present", "bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
            })
        else:
            manifest.append({"path": rel, "state": "deleted", "bytes": None, "sha256": None})
    return manifest


def decide(criteria: List[Dict[str, Any]], scope: Optional[Dict[str, Any]], integrity: Dict[str, Any]) -> str:
    if any(c["status"] != "pass" for c in criteria):
        return "fail"
    if integrity.get("status") == "fail":
        return "fail"
    if scope is None:
        return "incomplete"
    return "pass" if scope["status"] == "pass" else "fail"


def verify(root: Path, contract_path: Path, base: Optional[str] = None, python: str = sys.executable) -> Dict[str, Any]:
    root = Path(root).resolve()
    contract_path = Path(contract_path)
    if not contract_path.is_absolute():
        contract_path = root / contract_path
    if base is not None:
        resolve_commit(root, base)  # fail fast on an unknown base

    contract, integrity = load_contract_for_session(root, contract_path, base)

    scope = None
    manifest: List[Dict[str, Any]] = []
    if base is not None:
        changed = changed_files(root, base)
        scope = check_scope(contract, changed).to_dict()
        manifest = change_manifest(root, changed)

    criteria = [run_criterion(c, root, python).to_dict() for c in contract.criteria]
    identity = repository_identity(root)
    identity["name"] = root.name
    identity["base"] = base
    identity["base_commit"] = resolve_commit(root, base) if base else None

    return {
        "report_version": 1,
        "harness_version": __version__,
        "generated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "verdict": decide(criteria, scope, integrity),
        "disclaimer": DISCLAIMER,
        "contract": {
            "id": contract.id,
            "title": contract.title,
            "sha256": contract.sha256,
            "writer": contract.writer,
            "reviewer": contract.reviewer,
            "integrity": integrity,
        },
        "repository": identity,
        "environment": {
            "python": platform.python_version(),
            "implementation": platform.python_implementation(),
            "os": platform.system(),
        },
        "scope": scope,
        "change_manifest": manifest,
        "criteria": criteria,
    }


def summarize_counts(report: Dict[str, Any]) -> Dict[str, int]:
    counts = {"pass": 0, "fail": 0, "error": 0}
    for criterion in report["criteria"]:
        counts[criterion["status"]] = counts.get(criterion["status"], 0) + 1
    return counts


def _criterion_note(c: Dict[str, Any]) -> str:
    d = c["detail"]
    if "error" in d:
        return d["error"]
    if c["type"] == "command":
        note = f"exit {d.get('exit_code')} (expected {d.get('expected_exit')})"
        if "output_regex_matched" in d:
            note += ", output pattern " + ("matched" if d["output_regex_matched"] else "NOT matched")
        return note
    if c["type"] == "secret_scan":
        return f"{len(d['findings'])} finding(s) in {d['files_scanned']} file(s)"
    if c["type"] == "python_imports":
        return f"{len(d['violations'])} disallowed import(s) in {d['files_checked']} file(s)"
    if c["type"] == "file_exists":
        return "present" if d["exists"] else "missing"
    return ""


def render_markdown(report: Dict[str, Any]) -> str:
    c = report["contract"]
    repo = report["repository"]
    counts = summarize_counts(report)
    lines = [
        f"# Verification evidence: {c['id']} {c['title']}",
        "",
        f"**Verdict: {report['verdict'].upper()}** "
        f"({counts['pass']} passed, {counts['fail']} failed, {counts['error']} errored)",
        "",
        f"> {report['disclaimer']}",
        "",
        "| Field | Value |",
        "|---|---|",
        f"| Generated (UTC) | {report['generated_at']} |",
        f"| Harness version | {report['harness_version']} |",
        f"| Repository | {repo.get('name')} @ `{(repo.get('head') or 'n/a')[:12]}` ({repo.get('branch')}) |",
        f"| Base revision | {repo.get('base') or 'not given'} |",
        f"| Contract SHA-256 | `{c['sha256'][:16]}…` from {c['integrity']['source']} |",
        f"| Writer / reviewer | {c['writer']} / {c['reviewer']} |",
        f"| Environment | Python {report['environment']['python']} on {report['environment']['os']} |",
        "",
        "## Acceptance criteria",
        "",
        "| ID | Status | Check | Result | Time (s) |",
        "|---|---|---|---|---|",
    ]
    for cr in report["criteria"]:
        lines.append(
            f"| {cr['id']} | {cr['status'].upper()} | {cr['type']} | "
            f"{_criterion_note(cr)} | {cr['duration_s']} |"
        )
    lines += ["", "## Scope", ""]
    scope = report["scope"]
    if scope is None:
        lines.append("Not checked: no base revision was supplied, so the verdict cannot be `pass`.")
    else:
        lines.append(f"Status: **{scope['status'].upper()}** ({len(scope['changed'])} changed file(s))")
        for v in scope["violations"]:
            lines.append(f"- `{v['path']}`: {v['reason']}")
    if c["integrity"].get("status") == "fail":
        lines += ["", "**Contract integrity: FAIL.** The contract in the working tree differs from "
                  "the approved version at the base revision."]
    if report["change_manifest"]:
        lines += ["", "## Change manifest", "", "| Path | State | Bytes | SHA-256 |", "|---|---|---|---|"]
        for m in report["change_manifest"]:
            digest = f"`{m['sha256'][:16]}…`" if m["sha256"] else "-"
            lines.append(f"| `{m['path']}` | {m['state']} | {m['bytes'] if m['bytes'] is not None else '-'} | {digest} |")
    failing = [cr for cr in report["criteria"] if cr["status"] != "pass"]
    if failing:
        lines += ["", "## Failure details", ""]
        for cr in failing:
            lines += [f"### {cr['id']}: {cr['description']}", ""]
            d = cr["detail"]
            for key in ("findings", "violations", "errors"):
                for item in d.get(key, []):
                    lines.append("- " + ", ".join(f"{k}={v}" for k, v in item.items()))
            if d.get("error"):
                lines.append(f"- error: {d['error']}")
            if d.get("output_tail"):
                lines += ["```text", d["output_tail"], "```"]
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"
