# Verification evidence: C-001 Semantic version parsing and precedence library

**Verdict: FAIL** (6 passed, 1 failed, 0 errored)

> A pass verdict means the listed checks passed for this working tree. It does not prove the software is correct or complete; independent human review is still required before integration.

| Field | Value |
|---|---|
| Generated (UTC) | 2026-12-02T01:38:58+00:00 |
| Harness version | 0.1.0 |
| Repository | 02-regression @ `ab25052bd567` (main) |
| Base revision | session-start |
| Contract SHA-256 | `13d0ba8e8cac49cf…` from base-revision:session-start |
| Writer / reviewer | agent:implementation-session / human:alan |
| Environment | Python 3.9.6 on Darwin |

## Acceptance criteria

| ID | Status | Check | Result | Time (s) |
|---|---|---|---|---|
| AC-1 | PASS | command | exit 0 (expected 0), output pattern matched | 0.053 |
| AC-2 | PASS | command | exit 0 (expected 0), output pattern matched | 0.057 |
| AC-3 | FAIL | command | exit 1 (expected 0), output pattern matched | 0.058 |
| AC-4 | PASS | command | exit 0 (expected 0), output pattern matched | 0.057 |
| AC-5 | PASS | command | exit 0 (expected 0), output pattern matched | 0.058 |
| AC-6 | PASS | python_imports | 0 disallowed import(s) in 1 file(s) | 0.003 |
| AC-7 | PASS | secret_scan | 0 finding(s) in 3 file(s) | 0.002 |

## Scope

Status: **PASS** (1 changed file(s))

## Change manifest

| Path | State | Bytes | SHA-256 |
|---|---|---|---|
| `examples/semver/semver.py` | present | 4992 | `db5f822448b476ae…` |

## Failure details

### AC-3: Precedence follows SemVer section 11, including numeric pre-release identifiers

```text
First differing element 4:
'1.0.0-beta.11'
'1.0.0-beta.2'

  ['1.0.0-alpha',
   '1.0.0-alpha.1',
   '1.0.0-alpha.beta',
   '1.0.0-beta',
+  '1.0.0-beta.2',
   '1.0.0-beta.11',
-  '1.0.0-beta.2',
   '1.0.0-rc.1',
   '1.0.0',
   '1.0.1',
   '1.1.0',
   '1.10.0',
   '2.0.0']

======================================================================
FAIL: test_strictly_increasing (test_semver.TestAC3Precedence) (lower='1.0.0-beta.2', higher='1.0.0-beta.11')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "<repo>/examples/semver/tests/test_semver.py", line 74, in test_strictly_increasing
    self.assertEqual(semver.compare(lower, higher), -1)
AssertionError: 1 != -1

----------------------------------------------------------------------
Ran 4 tests in 0.001s

FAILED (failures=3)
```
