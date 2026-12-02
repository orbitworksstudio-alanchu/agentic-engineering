"""Command-line interface: ``python -m harness <command>``.

Exit codes:
    0  pass / valid
    1  fail (a check failed, scope violated, secret found)
    2  incomplete (scope not checked) -- 0 instead with --allow-incomplete
    3  usage or input error (invalid contract, unknown revision, bad notes)
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional

from . import __version__, secrets
from .contract import ContractError, parse
from .paths import PathError
from .handoff import NotesError, load_notes, render_handoff, render_review, validate_notes
from .scope import GitError, changed_files, check_scope
from .verify import VerifyError, load_contract_for_session, render_markdown, verify

EXIT_PASS, EXIT_FAIL, EXIT_INCOMPLETE, EXIT_ERROR = 0, 1, 2, 3


def _write_or_print(text: str, out: Optional[str]) -> None:
    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_text(text, encoding="utf-8")
        print(f"wrote {out}")
    else:
        sys.stdout.write(text)


def _load_contract_file(path: str):
    return parse(Path(path).read_text(encoding="utf-8"))


def cmd_validate(args) -> int:
    contract = _load_contract_file(args.contract)
    print(f"OK {contract.id}: {contract.title}")
    print(f"  writer={contract.writer} reviewer={contract.reviewer}")
    print(f"  {len(contract.criteria)} acceptance criteria, "
          f"{len(contract.allowed_paths)} allowed path pattern(s), sha256={contract.sha256[:16]}…")
    return EXIT_PASS


def cmd_scope(args) -> int:
    root = Path(args.root).resolve()
    contract, _ = load_contract_for_session(root, Path(args.contract).resolve(), args.base)
    changed = changed_files(root, args.base)
    result = check_scope(contract, changed)
    print(f"scope {result.status.upper()}: {len(changed)} changed file(s) since {args.base}")
    for path in changed:
        print(f"  {path}")
    for v in result.violations:
        print(f"  VIOLATION {v['path']}: {v['reason']}")
    return EXIT_PASS if result.status == "pass" else EXIT_FAIL


def cmd_scan(args) -> int:
    root = Path(args.root)
    # A plain directory name means "everything under it".
    patterns = [p.rstrip("/") + "/**" if (root / p).is_dir() else p for p in args.patterns] or ["**"]
    result = secrets.scan(root, patterns)
    for f in result["findings"]:
        print(f"{f['path']}:{f['line']}:{f['column']}: possible secret ({f['rule']})")
    for s in result["files_skipped"]:
        print(f"skipped {s['path']}: {s['reason']}")
    print(f"{len(result['findings'])} finding(s) in {result['files_scanned']} scanned file(s)")
    return EXIT_FAIL if result["findings"] else EXIT_PASS


def cmd_verify(args) -> int:
    report = verify(Path(args.root), Path(args.contract).resolve(), base=args.base)
    markdown = render_markdown(report)
    if args.out:
        out = Path(args.out)
        out.mkdir(parents=True, exist_ok=True)
        (out / "evidence.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        (out / "evidence.md").write_text(markdown, encoding="utf-8")
    for c in report["criteria"]:
        print(f"{c['id']:<6} {c['status'].upper():<6} {c['description']}")
    scope = report["scope"]
    print(f"scope  {scope['status'].upper() if scope else 'NOT CHECKED (no --base)'}")
    print(f"verdict {report['verdict'].upper()}")
    if args.out:
        print(f"evidence written to {args.out}/evidence.json and evidence.md")
    if report["verdict"] == "pass":
        return EXIT_PASS
    if report["verdict"] == "incomplete":
        return EXIT_PASS if args.allow_incomplete else EXIT_INCOMPLETE
    return EXIT_FAIL


def _contract_matching_report(args, report: dict):
    if args.base:
        root = Path(args.root).resolve()
        contract, _ = load_contract_for_session(root, Path(args.contract).resolve(), args.base)
    else:
        contract = _load_contract_file(args.contract)
    if contract.sha256 != report["contract"]["sha256"]:
        raise VerifyError(
            "the contract file does not match the contract recorded in the evidence report "
            "(SHA-256 differs); use the approved contract revision"
        )
    return contract


def _load_report(path: str) -> dict:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise VerifyError(f"invalid evidence report JSON: {exc}") from None


def cmd_handoff(args) -> int:
    report = _load_report(args.report)
    contract = _contract_matching_report(args, report)
    notes = load_notes(Path(args.notes)) if args.notes else validate_notes({})
    _write_or_print(render_handoff(contract, report, notes), args.out)
    return EXIT_PASS


def cmd_review(args) -> int:
    report = _load_report(args.report)
    contract = _contract_matching_report(args, report)
    _write_or_print(render_review(contract, report), args.out)
    return EXIT_PASS


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m harness",
        description="Contract-driven verification for agent-assisted changes.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--root", default=".", help="repository root (default: current directory)")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("validate", help="validate an implementation contract")
    p.add_argument("contract")
    p.set_defaults(func=cmd_validate)

    p = sub.add_parser("scope", help="check changed files against the contract's scope")
    p.add_argument("contract")
    p.add_argument("--base", required=True, help="base revision the session started from")
    p.set_defaults(func=cmd_scope)

    p = sub.add_parser("scan", help="scan files for likely secrets")
    p.add_argument("patterns", nargs="*", help="glob patterns or directories (default: **)")
    p.set_defaults(func=cmd_scan)

    p = sub.add_parser("verify", help="run all acceptance criteria and write evidence")
    p.add_argument("contract")
    p.add_argument("--base", help="base revision; enables scope and contract-integrity checks")
    p.add_argument("--out", help="directory for evidence.json and evidence.md")
    p.add_argument("--allow-incomplete", action="store_true",
                   help="exit 0 when the only gap is a missing scope check")
    p.set_defaults(func=cmd_verify)

    p = sub.add_parser("handoff", help="render a session handoff from evidence")
    p.add_argument("contract")
    p.add_argument("--report", required=True, help="evidence.json from verify")
    p.add_argument("--base", help="read the contract from this revision, as verify --base does")
    p.add_argument("--notes", help="JSON notes: completed, outstanding, decisions, risks")
    p.add_argument("--out", help="output file (default: stdout)")
    p.set_defaults(func=cmd_handoff)

    p = sub.add_parser("review", help="render an independent-review checklist from evidence")
    p.add_argument("contract")
    p.add_argument("--report", required=True, help="evidence.json from verify")
    p.add_argument("--base", help="read the contract from this revision, as verify --base does")
    p.add_argument("--out", help="output file (default: stdout)")
    p.set_defaults(func=cmd_review)
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except ContractError as exc:
        print("invalid contract:", file=sys.stderr)
        for problem in exc.problems:
            print(f"  - {problem}", file=sys.stderr)
        return EXIT_ERROR
    except (GitError, VerifyError, NotesError, PathError, FileNotFoundError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_ERROR
