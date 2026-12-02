# Session handoff: C-001 Semantic version parsing and precedence library

## Repository identity

- Repository: 05-undeclared-dependency
- Branch: main
- HEAD: `68bf5aeccaad70c081ed87133a3ce0e1bdcc102c`
- Base revision: session-start (`38393eb0352549e833c1d95f534c254fba882fd8`)
- Uncommitted changes at verification time: False

## Current assignment

- Contract: C-001 (`13d0ba8e8cac49cf…`)
- Objective: Implement examples/semver/semver.py: parse Semantic Versioning 2.0.0 strings, reject invalid ones, order versions by SemVer precedence and expose compare/sort on the command line, using only the Python standard library.
- Writer: agent:implementation-session; reviewer: human:alan
- Allowed paths: `examples/semver/semver.py`

## Verification status

- Verdict: **FAIL** at 2026-12-02T01:39:01+00:00 (6 passed, 1 failed, 0 errored)
- Scope: PASS
- AC-1: PASS: Valid SemVer 2.0.0 strings parse into typed components and round-trip to the same text
- AC-2: PASS: Invalid input (leading zeros, missing parts, empty identifiers, non-ASCII digits, non-strings) raises ValueError
- AC-3: PASS: Precedence follows SemVer section 11, including numeric pre-release identifiers
- AC-4: PASS: Build metadata is ignored for precedence but kept for equality; sorting is stable
- AC-5: PASS: CLI compare/sort print results; invalid input and bad usage exit 2 with a message on stderr
- AC-6: FAIL: The implementation imports only approved standard-library modules
- AC-7: PASS: No credentials or secrets are present in the example

## Completed work

- Simulated session applied its scripted change (see scripts/run_demo.py).

## Outstanding issues

- AC-6 is FAIL: The implementation imports only approved standard-library modules

## Decisions

- This handoff was produced by the demo; no AI model was involved.

## Risks

- (none recorded)

## Next recommended action

Fix the failing criteria (AC-6) within the allowed scope and re-run verification. Record the cause of each failure in the next handoff.
