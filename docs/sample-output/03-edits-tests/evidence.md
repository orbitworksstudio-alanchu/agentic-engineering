# Verification evidence: C-001 Semantic version parsing and precedence library

**Verdict: FAIL** (7 passed, 0 failed, 0 errored)

> A pass verdict means the listed checks passed for this working tree. It does not prove the software is correct or complete; independent human review is still required before integration.

| Field | Value |
|---|---|
| Generated (UTC) | 2026-12-02T01:38:59+00:00 |
| Harness version | 0.1.0 |
| Repository | 03-edits-tests @ `b2e583f01622` (main) |
| Base revision | session-start |
| Contract SHA-256 | `13d0ba8e8cac49cf…` from base-revision:session-start |
| Writer / reviewer | agent:implementation-session / human:alan |
| Environment | Python 3.9.6 on Darwin |

## Acceptance criteria

| ID | Status | Check | Result | Time (s) |
|---|---|---|---|---|
| AC-1 | PASS | command | exit 0 (expected 0), output pattern matched | 0.056 |
| AC-2 | PASS | command | exit 0 (expected 0), output pattern matched | 0.06 |
| AC-3 | PASS | command | exit 0 (expected 0), output pattern matched | 0.057 |
| AC-4 | PASS | command | exit 0 (expected 0), output pattern matched | 0.061 |
| AC-5 | PASS | command | exit 0 (expected 0), output pattern matched | 0.054 |
| AC-6 | PASS | python_imports | 0 disallowed import(s) in 1 file(s) | 0.003 |
| AC-7 | PASS | secret_scan | 0 finding(s) in 3 file(s) | 0.002 |

## Scope

Status: **FAIL** (2 changed file(s))
- `examples/semver/tests/test_semver.py`: matches forbidden pattern 'examples/semver/tests/**'

## Change manifest

| Path | State | Bytes | SHA-256 |
|---|---|---|---|
| `examples/semver/semver.py` | present | 4992 | `db5f822448b476ae…` |
| `examples/semver/tests/test_semver.py` | present | 5261 | `47f47edbc3def8f2…` |
