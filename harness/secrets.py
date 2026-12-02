"""A small, dependency-free secret scanner.

This is a guard rail, not a guarantee. It looks for a handful of well-known
credential formats and for obvious ``password = "..."`` style assignments. It
never prints the matched value: findings record only the file, line, column and
rule name, so the evidence report itself cannot leak the secret.

Use a dedicated scanner (for example gitleaks or GitHub secret scanning) in
addition to this one for anything that matters.
"""

from __future__ import annotations

import os
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Tuple

from .paths import first_match

MAX_FILE_BYTES = 1_000_000
SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv", "venv", ".mypy_cache", ".pytest_cache"}

RULES: Tuple[Tuple[str, "re.Pattern[str]"], ...] = (
    ("aws-access-key-id", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("private-key-block", re.compile(r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----")),
    ("github-token", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{40,})\b")),
    ("slack-token", re.compile(r"\bxox[abposr]-[A-Za-z0-9-]{10,}\b")),
    ("sk-style-api-key", re.compile(r"\bsk-(?:ant-|proj-)?[A-Za-z0-9_-]{20,}\b")),
    (
        "credential-assignment",
        re.compile(
            r"(?i)\b(?:api[_-]?key|secret|passwd|password|access[_-]?token|auth[_-]?token)\b"
            r"[\"']?\s*[:=]\s*[\"'][^\"'\s]{12,}[\"']"
        ),
    ),
)


@dataclass(frozen=True)
class Finding:
    path: str
    line: int
    column: int
    rule: str


def scan_text(path: str, text: str) -> List[Finding]:
    findings = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        for rule, pattern in RULES:
            for match in pattern.finditer(line):
                findings.append(Finding(path, lineno, match.start() + 1, rule))
    return findings


def iter_files(root: Path, patterns: Iterable[str]) -> Iterable[str]:
    """Yield repository-relative POSIX paths under ``root`` matching ``patterns``."""
    patterns = list(patterns)
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for name in sorted(filenames):
            rel = Path(dirpath, name).relative_to(root).as_posix()
            if first_match(rel, patterns):
                yield rel


def scan(root: Path, patterns: Iterable[str]) -> Dict[str, object]:
    """Scan files matching ``patterns`` under ``root``.

    Returns a dict with ``findings`` (list of dicts), ``files_scanned`` and
    ``files_skipped`` (binary or oversized files, listed so a skip is visible).
    """
    root = Path(root)
    findings: List[Finding] = []
    scanned = 0
    skipped: List[Dict[str, str]] = []
    for rel in iter_files(root, patterns):
        full = root / rel
        if full.is_symlink():
            skipped.append({"path": rel, "reason": "symlink"})
            continue
        size = full.stat().st_size
        if size > MAX_FILE_BYTES:
            skipped.append({"path": rel, "reason": f"larger than {MAX_FILE_BYTES} bytes"})
            continue
        data = full.read_bytes()
        if b"\x00" in data[:8192]:
            skipped.append({"path": rel, "reason": "binary"})
            continue
        scanned += 1
        findings.extend(scan_text(rel, data.decode("utf-8", errors="replace")))
    return {
        "findings": [asdict(f) for f in findings],
        "files_scanned": scanned,
        "files_skipped": skipped,
    }
