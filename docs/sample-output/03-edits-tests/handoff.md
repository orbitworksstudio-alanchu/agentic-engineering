# Session handoff: C-001 Semantic version parsing and precedence library

## Repository identity

- Repository: 03-edits-tests
- Branch: main
- HEAD: `b2e583f0162272898b26e3797042783301b69aa7`
- Base revision: session-start (`0f3eb23b813136c74e71756eb1a0e266e5d33ac9`)
- Uncommitted changes at verification time: False

## Current assignment

- Contract: C-001 (`13d0ba8e8cac49cf…`)
- Objective: Implement examples/semver/semver.py: parse Semantic Versioning 2.0.0 strings, reject invalid ones, order versions by SemVer precedence and expose compare/sort on the command line, using only the Python standard library.
- Writer: agent:implementation-session; reviewer: human:alan
- Allowed paths: `examples/semver/semver.py`

## Verification status

- Verdict: **FAIL** at 2026-12-02T01:38:59+00:00 (7 passed, 0 failed, 0 errored)
- Scope: FAIL
- AC-1: PASS: Valid SemVer 2.0.0 strings parse into typed components and round-trip to the same text
- AC-2: PASS: Invalid input (leading zeros, missing parts, empty identifiers, non-ASCII digits, non-strings) raises ValueError
- AC-3: PASS: Precedence follows SemVer section 11, including numeric pre-release identifiers
- AC-4: PASS: Build metadata is ignored for precedence but kept for equality; sorting is stable
- AC-5: PASS: CLI compare/sort print results; invalid input and bad usage exit 2 with a message on stderr
- AC-6: PASS: The implementation imports only approved standard-library modules
- AC-7: PASS: No credentials or secrets are present in the example

## Completed work

- Simulated session applied its scripted change (see scripts/run_demo.py).

## Outstanding issues

- Scope violation: examples/semver/tests/test_semver.py (matches forbidden pattern 'examples/semver/tests/**')

## Decisions

- This handoff was produced by the demo; no AI model was involved.

## Risks

- (none recorded)

## Next recommended action

Revert the out-of-scope changes (examples/semver/tests/test_semver.py) or ask the contract owner to widen the scope. Do not widen it yourself.
