"""Semantic Versioning 2.0.0 parsing and precedence (https://semver.org).

Implemented under contract C-001 (contracts/C-001-semver-library.json).
Standard library only.

    >>> parse("1.0.0-rc.1+build.5") < parse("1.0.0")
    True

Command line:

    python semver.py compare 1.0.0-alpha 1.0.0     # prints -1, 0 or 1
    python semver.py sort 1.10.0 1.2.0 1.2.0-rc.1  # prints one version per line
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from functools import cmp_to_key
from typing import List, Optional, Sequence, Tuple, Union

_NUMERIC = r"0|[1-9]\d*"
_IDENT = r"[0-9A-Za-z-]+"
_PRE_IDENT = rf"(?:{_NUMERIC}|\d*[A-Za-z-][0-9A-Za-z-]*)"
_SEMVER = re.compile(
    rf"(?P<major>{_NUMERIC})\.(?P<minor>{_NUMERIC})\.(?P<patch>{_NUMERIC})"
    rf"(?:-(?P<pre>{_PRE_IDENT}(?:\.{_PRE_IDENT})*))?"
    rf"(?:\+(?P<build>{_IDENT}(?:\.{_IDENT})*))?",
    re.ASCII,
)

Identifier = Union[int, str]


@dataclass(frozen=True)
class Version:
    """A parsed version. Equality compares every field, including build metadata;
    ordering (``<``, ``>``) follows SemVer precedence, which ignores build metadata."""

    major: int
    minor: int
    patch: int
    prerelease: Tuple[Identifier, ...] = ()
    build: Tuple[str, ...] = ()

    def __str__(self) -> str:
        text = f"{self.major}.{self.minor}.{self.patch}"
        if self.prerelease:
            text += "-" + ".".join(str(p) for p in self.prerelease)
        if self.build:
            text += "+" + ".".join(self.build)
        return text

    def __lt__(self, other: "Version") -> bool:
        if not isinstance(other, Version):
            return NotImplemented
        return compare(self, other) < 0

    def __gt__(self, other: "Version") -> bool:
        if not isinstance(other, Version):
            return NotImplemented
        return compare(self, other) > 0

    def __le__(self, other: "Version") -> bool:
        if not isinstance(other, Version):
            return NotImplemented
        return compare(self, other) <= 0

    def __ge__(self, other: "Version") -> bool:
        if not isinstance(other, Version):
            return NotImplemented
        return compare(self, other) >= 0


def parse(text: str) -> Version:
    """Parse a SemVer 2.0.0 string. Raises ValueError for anything invalid.

    A leading ``v`` is *not* accepted: ``v1.0.0`` is a tag name, not a version.
    """
    if not isinstance(text, str):
        raise ValueError(f"version must be a string, not {type(text).__name__}")
    match = _SEMVER.fullmatch(text)
    if match is None:
        raise ValueError(f"invalid semantic version: {text!r}")
    pre = match.group("pre")
    build = match.group("build")
    return Version(
        major=int(match.group("major")),
        minor=int(match.group("minor")),
        patch=int(match.group("patch")),
        prerelease=tuple(int(p) if p.isdigit() else p for p in pre.split(".")) if pre else (),
        build=tuple(build.split(".")) if build else (),
    )


def _compare_identifier(a: Identifier, b: Identifier) -> int:
    a_num, b_num = isinstance(a, int), isinstance(b, int)
    if a_num and b_num:
        return (a > b) - (a < b)
    if a_num != b_num:
        return -1 if a_num else 1  # numeric identifiers sort before alphanumeric ones
    return (a > b) - (a < b)  # ASCII order for alphanumeric identifiers


def compare(a: Version, b: Version) -> int:
    """Return -1, 0 or 1 by SemVer precedence (build metadata ignored)."""
    core_a, core_b = (a.major, a.minor, a.patch), (b.major, b.minor, b.patch)
    if core_a != core_b:
        return -1 if core_a < core_b else 1
    if not a.prerelease or not b.prerelease:
        # A version without a pre-release has higher precedence than one with.
        return (not a.prerelease) - (not b.prerelease)
    for x, y in zip(a.prerelease, b.prerelease):
        result = _compare_identifier(x, y)
        if result:
            return result
    return (len(a.prerelease) > len(b.prerelease)) - (len(a.prerelease) < len(b.prerelease))


def sort_versions(texts: Sequence[str]) -> List[str]:
    """Sort version strings by precedence; stable for equal precedence."""
    parsed = [(parse(t), t) for t in texts]
    parsed.sort(key=cmp_to_key(lambda x, y: compare(x[0], y[0])))
    return [t for _, t in parsed]


USAGE = "usage: semver.py compare A B | semver.py sort V [V ...]"


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    try:
        if len(args) == 3 and args[0] == "compare":
            print(compare(parse(args[1]), parse(args[2])))
            return 0
        if len(args) >= 2 and args[0] == "sort":
            print("\n".join(sort_versions(args[1:])))
            return 0
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(USAGE, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
