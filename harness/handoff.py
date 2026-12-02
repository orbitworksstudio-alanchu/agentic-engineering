"""Session handoffs and independent-review checklists.

A handoff is written at the end of every session (or at a checkpoint) so the
next session, human or agent, can resume from facts instead of memory. The
verification facts come from the evidence report; the narrative parts (what
was done, decisions, risks) come from a small notes file written by the
session that is handing off.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

from .contract import Contract
from .verify import summarize_counts

NOTE_KEYS = ("completed", "outstanding", "decisions", "risks")


class NotesError(ValueError):
    pass


def load_notes(path: Path) -> Dict[str, List[str]]:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise NotesError(f"invalid JSON in notes: {exc}") from None
    return validate_notes(data)


def validate_notes(data: Any) -> Dict[str, List[str]]:
    if not isinstance(data, dict):
        raise NotesError("notes must be a JSON object")
    unknown = sorted(set(data) - set(NOTE_KEYS))
    if unknown:
        raise NotesError(f"unknown note keys: {', '.join(unknown)} (allowed: {', '.join(NOTE_KEYS)})")
    notes = {}
    for key in NOTE_KEYS:
        value = data.get(key, [])
        if not isinstance(value, list) or not all(isinstance(v, str) and v.strip() for v in value):
            raise NotesError(f"notes.{key} must be a list of non-empty strings")
        notes[key] = [v.strip() for v in value]
    return notes


def next_action(report: Dict[str, Any]) -> str:
    """Pick the single most important next step from the evidence.

    Order matters: a leaked secret outranks everything, then rule-breaking
    (contract edits, scope), then failing checks, then missing evidence.
    """
    criteria = report["criteria"]
    leaked = [c for c in criteria if c["type"] == "secret_scan" and c["detail"].get("findings")]
    if leaked:
        files = sorted({f["path"] for c in leaked for f in c["detail"]["findings"]})
        return ("STOP. Remove the credential(s) from " + ", ".join(files) +
                ", treat them as compromised and rotate them, then re-run verification. "
                "Do not push this branch.")
    if report["contract"]["integrity"].get("status") == "fail":
        return ("Restore the contract to its approved version. Contract changes need a new, "
                "human-approved contract revision before a session starts.")
    scope = report.get("scope")
    if scope and scope["status"] == "fail":
        paths = ", ".join(v["path"] for v in scope["violations"])
        return (f"Revert the out-of-scope changes ({paths}) or ask the contract owner to widen "
                "the scope. Do not widen it yourself.")
    failing = [c["id"] for c in criteria if c["status"] != "pass"]
    if failing:
        return (f"Fix the failing criteria ({', '.join(failing)}) within the allowed scope and "
                "re-run verification. Record the cause of each failure in the next handoff.")
    if report["verdict"] == "incomplete":
        return "Re-run verification with --base <revision> so the scope of the change is checked."
    return (f"Request independent review from {report['contract']['reviewer']}. "
            "Do not integrate until the review is recorded.")


def _bullets(items: List[str], empty: str) -> List[str]:
    return [f"- {item}" for item in items] if items else [f"- {empty}"]


def render_handoff(contract: Contract, report: Dict[str, Any], notes: Dict[str, List[str]]) -> str:
    repo = report["repository"]
    counts = summarize_counts(report)
    auto_outstanding = [
        f"{c['id']} is {c['status'].upper()}: {c['description']}"
        for c in report["criteria"] if c["status"] != "pass"
    ]
    scope = report.get("scope")
    if scope and scope["violations"]:
        auto_outstanding += [f"Scope violation: {v['path']} ({v['reason']})" for v in scope["violations"]]
    if report["contract"]["integrity"].get("status") == "fail":
        auto_outstanding.append("Contract integrity: the contract was modified during the session")
    lines = [
        f"# Session handoff: {contract.id} {contract.title}",
        "",
        "## Repository identity",
        "",
        f"- Repository: {repo.get('name')}",
        f"- Branch: {repo.get('branch')}",
        f"- HEAD: `{repo.get('head')}`",
        f"- Base revision: {repo.get('base') or 'not given'}"
        + (f" (`{repo['base_commit']}`)" if repo.get("base_commit") else ""),
        f"- Uncommitted changes at verification time: {repo.get('dirty')}",
        "",
        "## Current assignment",
        "",
        f"- Contract: {contract.id} (`{contract.sha256[:16]}…`)",
        f"- Objective: {contract.objective}",
        f"- Writer: {contract.writer}; reviewer: {contract.reviewer}",
        f"- Allowed paths: {', '.join(f'`{p}`' for p in contract.allowed_paths)}",
        "",
        "## Verification status",
        "",
        f"- Verdict: **{report['verdict'].upper()}** at {report['generated_at']} "
        f"({counts['pass']} passed, {counts['fail']} failed, {counts['error']} errored)",
        f"- Scope: {scope['status'].upper() if scope else 'NOT CHECKED'}",
    ]
    lines += [f"- {c['id']}: {c['status'].upper()}: {c['description']}" for c in report["criteria"]]
    lines += ["", "## Completed work", ""] + _bullets(notes["completed"], "(none recorded)")
    lines += ["", "## Outstanding issues", ""] + _bullets(
        auto_outstanding + notes["outstanding"], "(none)")
    lines += ["", "## Decisions", ""] + _bullets(notes["decisions"], "(none recorded)")
    lines += ["", "## Risks", ""] + _bullets(notes["risks"], "(none recorded)")
    lines += ["", "## Next recommended action", "", next_action(report), ""]
    return "\n".join(lines)


def render_review(contract: Contract, report: Dict[str, Any]) -> str:
    """An independent-review checklist pre-filled with facts from the evidence."""
    counts = summarize_counts(report)
    scope = report.get("scope")
    lines = [
        f"# Independent review: {contract.id} {contract.title}",
        "",
        f"Reviewer: {contract.reviewer} (must not be the writer, {contract.writer})",
        "",
        "## Evidence on record",
        "",
        f"- Verdict: {report['verdict'].upper()} ({counts['pass']} passed, "
        f"{counts['fail']} failed, {counts['error']} errored)",
        f"- Contract SHA-256: `{contract.sha256}`",
        f"- Contract read from: {report['contract']['integrity']['source']}",
        f"- Scope: {scope['status'].upper() if scope else 'NOT CHECKED'}",
        f"- HEAD: `{report['repository'].get('head')}`",
        "",
        "## Changed files to read in full",
        "",
    ]
    manifest = report.get("change_manifest") or []
    lines += [f"- [ ] `{m['path']}` ({m['state']}, sha256 `{(m['sha256'] or '-')[:16]}`)" for m in manifest] or [
        "- [ ] No change manifest (verification ran without --base): obtain the diff manually."]
    lines += [
        "",
        "## Reviewer checklist",
        "",
        "- [ ] I re-ran verification myself or confirmed the evidence matches HEAD above.",
        "- [ ] Each acceptance criterion actually tests what its description claims.",
        "- [ ] The tests include negative cases and would fail on a plausible bug.",
        "- [ ] No change weakens, skips or deletes an existing check.",
        "- [ ] No new dependency, network access or permission was introduced without approval.",
        "- [ ] Error handling and failure messages are understandable.",
        "- [ ] Documentation claims match the implementation.",
        "- [ ] Nothing in the diff is secret, personal or machine-specific.",
        "",
        "## Decision",
        "",
        "- [ ] Approve for integration",
        "- [ ] Request changes (list them below)",
        "",
        "Findings:",
        "",
        "Signed off by: ____________________  Date: __________",
        "",
    ]
    return "\n".join(lines)
