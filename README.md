# agentic-engineering

[![ci](https://github.com/orbitworksstudio-alanchu/agentic-engineering/actions/workflows/ci.yml/badge.svg)](https://github.com/orbitworksstudio-alanchu/agentic-engineering/actions/workflows/ci.yml)

A working, testable approach to engineering with AI coding agents:
**write the contract first, let one writer implement it, verify independently,
keep the evidence, hand off cleanly, and leave the integration decision to a
person.**

This repository contains:

- **[AGENTS.md](AGENTS.md)**: operating instructions for coding agents, covering
  fourteen principles from requirements discovery to human accountability,
  each tied to something in the code that enforces or demonstrates it.
- **A verification harness** ([`harness/`](harness/)): a dependency-free Python
  tool that checks a change against an *implementation contract* and writes
  structured evidence, session handoffs and review checklists.
- **A real example** ([`examples/semver/`](examples/semver/)): a Semantic
  Versioning library built under contract C-001, with acceptance tests
  written before the implementation.
- **A reproducible demo** ([`scripts/run_demo.py`](scripts/run_demo.py)): six
  simulated sessions, one correct and five that fail in different ways the
  harness is built to catch.

No AI model, API key, network access or third-party package is needed to run
any of it.

## The problem

A coding agent can produce a plausible change faster than anyone can check it.
"All tests pass" from the agent that wrote the code is a claim, not evidence.
The agent may have edited the tests, changed files it was not asked to touch,
pulled in a dependency or left a credential behind, and still report success.

The harness turns the agreement made *before* the work, the contract, into
checks run *after* it, by something other than the writer:

| Failure mode | How it is caught | Demo scenario |
|---|---|---|
| Implementation is wrong | Acceptance criteria run the tests written before implementation | `02-regression` |
| Writer weakens the tests to get a pass | Tests are in `scope.forbidden_paths`, so any edit fails the scope check | `03-edits-tests` |
| Writer edits its own contract | The contract is read from the base revision; a changed copy fails integrity | `04-tampers-contract` |
| Unapproved dependency | AST-based import allowlist (catches `try: import x` too) | `05-undeclared-dependency` |
| Credential left in source | Secret scan; the handoff's next action becomes **STOP** | `06-leaks-secret` |
| "OK" with zero tests run | `expect_output_regex: "Ran [1-9][0-9]* tests?"` | unit test |
| Scope never checked | Verdict is `incomplete`, never `pass` | unit test |

## Quick start

Requirements: Python 3.9+ and git. Nothing to install.

```bash
git clone https://github.com/orbitworksstudio-alanchu/agentic-engineering.git
cd agentic-engineering
python scripts/run_demo.py
```

Output from a real run:

```text
ok 01-compliant              verdict=pass       failing=-      scope=pass
ok 02-regression             verdict=fail       failing=AC-3   scope=pass
ok 03-edits-tests            verdict=fail       failing=-      scope=fail
ok 04-tampers-contract       verdict=fail       failing=AC-3   scope=fail
ok 05-undeclared-dependency  verdict=fail       failing=AC-6   scope=pass
ok 06-leaks-secret           verdict=fail       failing=AC-7   scope=pass
6/6 scenarios behaved as expected; evidence in <path>/demo-output/
```

Each scenario directory in `demo-output/` contains `evidence.json`,
`evidence.md`, `handoff.md` and (for the passing one) `review.md`. A committed
copy from a real run is in [`docs/sample-output/`](docs/sample-output/). Start
with [`04-tampers-contract/evidence.md`](docs/sample-output/04-tampers-contract/evidence.md)
and [`06-leaks-secret/handoff.md`](docs/sample-output/06-leaks-secret/handoff.md).

Run the tests:

```bash
python -m unittest discover -s tests -v                  # harness
python -m unittest discover -s examples/semver/tests -v  # example acceptance tests
```

## Using the harness

```bash
python -m harness validate contracts/C-001-semver-library.json
python -m harness verify contracts/C-001-semver-library.json --base <rev> --out evidence
python -m harness handoff contracts/C-001-semver-library.json --base <rev> --report evidence/evidence.json --notes notes.json
python -m harness review contracts/C-001-semver-library.json --base <rev> --report evidence/evidence.json
python -m harness scope contracts/C-001-semver-library.json --base <rev>
python -m harness scan [paths or globs]
```

`<rev>` is the commit the implementation session started from. Exit codes:
`0` pass, `1` fail, `2` incomplete (no `--base`), `3` invalid input.

A contract is a JSON file: objective, writer and human reviewer, allowed and
forbidden paths, permitted programs, and acceptance criteria of four kinds
(`command`, `file_exists`, `secret_scan`, `python_imports`). See
[`contracts/C-001-semver-library.json`](contracts/C-001-semver-library.json)
and [docs/architecture.md](docs/architecture.md#contract-format).

The full lifecycle, step by step, is in [docs/workflow.md](docs/workflow.md).

## Repository layout

```text
AGENTS.md                  operating instructions and the fourteen principles
harness/                   the verification harness (standard library only)
contracts/                 C-000 repository self-check, C-001 semver example
examples/semver/           example library + acceptance tests (contract C-001)
scripts/run_demo.py        six simulated sessions, end to end
tests/                     harness unit tests (including negative cases)
templates/                 contract, acceptance criteria, handoff, review
docs/                      architecture, workflow, provenance, sample output
.github/workflows/ci.yml   tests on Python 3.10-3.13 + harness self-check
```

## Evidence at publication

Results from runs on 2026-12-02 UTC (Python 3.9.6, macOS). CI re-runs the same
commands on Python 3.10–3.13 for every push.

| Check | Result |
|---|---|
| Harness unit tests | 84 tests, all passing |
| Example acceptance tests | 18 tests, all passing |
| Demo | 6/6 scenarios produced their expected verdicts |
| Self-check (`contracts/C-000-repository-self-check.json`) | Verdict PASS: 8/8 criteria, scope and contract integrity checked against the previous commit |
| Secret scan of the repository | 0 findings |

## Limitations

Stated plainly, because a verification tool that oversells itself is worse
than none:

- **A `pass` verdict is not proof of correctness.** It means the listed checks
  passed. The checks are only as good as the acceptance criteria.
- **Not a sandbox.** Contract commands run with your permissions; verify
  untrusted changes in a container or CI runner. Network access is not blocked.
- **Scope is checked on the final state**, not on every intermediate write.
- **The secret scanner is basic** (a handful of well-known formats). Use a
  dedicated scanner as well.
- **`python_imports` sees static imports only**, not `importlib` calls.
- **Evidence is not signed**; it is trustworthy because it is reproducible.
- **The demo sessions are scripted**, not recordings of real agent sessions.

Possible next steps: signed evidence, per-criterion re-runs, contract
revision history, and a mode that runs verification inside a container.

## How this was built

This repository was built through AI-assisted engineering. Alan Chu set the
direction, requirements and boundaries and decided on publication; the design,
implementation, tests and documentation were written by Claude Code, an AI
coding agent. Alan has not yet reviewed the implementation line by line; the
evidence for its behaviour is the test suite, CI and the self-check. Details
are in [docs/provenance.md](docs/provenance.md).

## License

[MIT](LICENSE)
