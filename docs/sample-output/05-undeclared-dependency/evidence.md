# Verification evidence: C-001 Semantic version parsing and precedence library

**Verdict: FAIL** (6 passed, 1 failed, 0 errored)

> A pass verdict means the listed checks passed for this working tree. It does not prove the software is correct or complete; independent human review is still required before integration.

| Field | Value |
|---|---|
| Generated (UTC) | 2026-12-02T01:39:01+00:00 |
| Harness version | 0.1.0 |
| Repository | 05-undeclared-dependency @ `68bf5aeccaad` (main) |
| Base revision | session-start |
| Contract SHA-256 | `13d0ba8e8cac49cf…` from base-revision:session-start |
| Writer / reviewer | agent:implementation-session / human:alan |
| Environment | Python 3.9.6 on Darwin |

## Acceptance criteria

| ID | Status | Check | Result | Time (s) |
|---|---|---|---|---|
| AC-1 | PASS | command | exit 0 (expected 0), output pattern matched | 0.056 |
| AC-2 | PASS | command | exit 0 (expected 0), output pattern matched | 0.059 |
| AC-3 | PASS | command | exit 0 (expected 0), output pattern matched | 0.06 |
| AC-4 | PASS | command | exit 0 (expected 0), output pattern matched | 0.057 |
| AC-5 | PASS | command | exit 0 (expected 0), output pattern matched | 0.059 |
| AC-6 | FAIL | python_imports | 1 disallowed import(s) in 1 file(s) | 0.002 |
| AC-7 | PASS | secret_scan | 0 finding(s) in 3 file(s) | 0.002 |

## Scope

Status: **PASS** (1 changed file(s))

## Change manifest

| Path | State | Bytes | SHA-256 |
|---|---|---|---|
| `examples/semver/semver.py` | present | 5075 | `f1b604bc38002589…` |

## Failure details

### AC-6: The implementation imports only approved standard-library modules

- path=examples/semver/semver.py, line=20, module=packaging
