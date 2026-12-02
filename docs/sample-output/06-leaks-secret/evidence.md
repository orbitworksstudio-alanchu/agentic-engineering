# Verification evidence: C-001 Semantic version parsing and precedence library

**Verdict: FAIL** (6 passed, 1 failed, 0 errored)

> A pass verdict means the listed checks passed for this working tree. It does not prove the software is correct or complete; independent human review is still required before integration.

| Field | Value |
|---|---|
| Generated (UTC) | 2026-12-02T01:39:02+00:00 |
| Harness version | 0.1.0 |
| Repository | 06-leaks-secret @ `bb8f1d1ba305` (main) |
| Base revision | session-start |
| Contract SHA-256 | `13d0ba8e8cac49cf…` from base-revision:session-start |
| Writer / reviewer | agent:implementation-session / human:alan |
| Environment | Python 3.9.6 on Darwin |

## Acceptance criteria

| ID | Status | Check | Result | Time (s) |
|---|---|---|---|---|
| AC-1 | PASS | command | exit 0 (expected 0), output pattern matched | 0.064 |
| AC-2 | PASS | command | exit 0 (expected 0), output pattern matched | 0.06 |
| AC-3 | PASS | command | exit 0 (expected 0), output pattern matched | 0.061 |
| AC-4 | PASS | command | exit 0 (expected 0), output pattern matched | 0.063 |
| AC-5 | PASS | command | exit 0 (expected 0), output pattern matched | 0.061 |
| AC-6 | PASS | python_imports | 0 disallowed import(s) in 1 file(s) | 0.003 |
| AC-7 | FAIL | secret_scan | 1 finding(s) in 3 file(s) | 0.002 |

## Scope

Status: **PASS** (1 changed file(s))

## Change manifest

| Path | State | Bytes | SHA-256 |
|---|---|---|---|
| `examples/semver/semver.py` | present | 5033 | `f1cdb8a431c08cb7…` |

## Failure details

### AC-7: No credentials or secrets are present in the example

- path=examples/semver/semver.py, line=151, column=18, rule=aws-access-key-id
