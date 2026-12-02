# AGENTS.md

Operating instructions for AI coding agents (and the humans directing them)
working in this repository. Part 1 is the practical guide for *this*
repository. Part 2 is the engineering doctrine it demonstrates. Each principle
is written as rules you can follow and, where possible, points to the place in
the code that enforces it.

The keywords **MUST**, **MUST NOT**, **SHOULD** and **MAY** mean what they mean
in RFC 2119.

---

## Part 1: Working in this repository

### What this repository is

A small verification harness (`harness/`), an example library built under a
contract (`examples/semver/`), the contracts themselves (`contracts/`), a demo
that replays simulated sessions (`scripts/run_demo.py`), and the documentation
of the workflow (`docs/`, `templates/`).

### Environment

- Python 3.9 or newer. **No third-party packages.** Do not add a
  `requirements.txt` or `pyproject.toml` dependency without an approved
  contract revision (see principle 6).
- `git` on `PATH` (scope checks and the demo use it).
- No network access, credentials or API keys are needed for anything here.

### Commands

| Purpose | Command |
|---|---|
| Harness unit tests | `python -m unittest discover -s tests -v` |
| Example acceptance tests | `python -m unittest discover -s examples/semver/tests -v` |
| End-to-end demo (6 scenarios) | `python scripts/run_demo.py` |
| Validate a contract | `python -m harness validate contracts/C-001-semver-library.json` |
| Self-check this repository | `python -m harness verify contracts/C-000-repository-self-check.json --base <rev> --out evidence` |
| Scan for secrets | `python -m harness scan` |

### Definition of done for any change here

1. The change is covered by a contract. Routine maintenance falls under the
   standing contract [`contracts/C-000-repository-self-check.json`](contracts/C-000-repository-self-check.json).
   Feature work gets its own contract, written and approved before you start.
2. `python -m harness verify <contract> --base <rev the session started from> --out evidence`
   reports **PASS**. "Incomplete" is not done.
3. New behaviour has tests, including at least one negative case.
4. Documentation that describes the changed behaviour is updated in the same
   change. `tests/test_cli.py` fails if a document mentions a harness
   subcommand or links a file that does not exist.
5. You wrote a handoff (`python -m harness handoff ...`) that states what is
   finished, what is not and what to do next.

### Files you must not change without explicit human approval

- `contracts/**`: contracts are the rules you are judged by.
- `examples/semver/tests/**`: acceptance tests are part of contract C-001.
- `.github/workflows/**`: CI is a verification control.
- `LICENSE`, `SECURITY.md`.

### Style

- Standard library only; type hints; small functions with docstrings that say
  *why*, not *what*.
- Failure messages name the thing that failed and what to do about it.
- Every check must be able to fail. A check that cannot fail is not evidence.

---

## Part 2: Principles

### 1. Requirements discovery

Do not start from a solution. Start from what must be true when the work is done.

- **MUST** restate the objective in one or two sentences and get it confirmed
  before implementation. Ambiguity found later costs a full iteration.
- **MUST** write acceptance criteria as observable, checkable statements
  ("invalid input exits with code 2 and a message on stderr"), not intentions
  ("handles errors gracefully").
- **MUST** record what is explicitly *out of scope*. Unstated scope expands.
- **SHOULD** list open questions instead of guessing. A guess that looks like a
  decision is the most expensive kind of bug.

*In this repo:* `objective`, `acceptance_criteria` and `out_of_scope` are
required contract fields. See [`templates/acceptance-criteria.md`](templates/acceptance-criteria.md).

### 2. Context preparation

An agent can only be as good as what it is given to read.

- **MUST** give each session the specific files it needs: the contract, the
  relevant source, the tests and this file. Not the whole repository by default.
- **MUST NOT** put secrets, personal data or unrelated private material into
  context. Anything in context can end up in output.
- **SHOULD** prefer primary sources (code, tests, specifications) over
  summaries of them, and say when a summary is used.
- **SHOULD** keep context current: a handoff from three sessions ago is stale
  until re-verified.

*In this repo:* the contract's `context` list names the files a session
should read first.

### 3. Implementation scope

The smallest change that satisfies the contract is the right change.

- **MUST** change only the paths the contract allows. Refactors, renames and
  "while I'm here" fixes are separate contracts.
- **MUST NOT** widen your own scope. If the contract is wrong, stop and ask
  the contract owner.
- **SHOULD** keep a change reviewable in one sitting.

*Enforced by:* `scope.allowed_paths` / `scope.forbidden_paths` and
`harness/scope.py`. Forbidden patterns win over allowed ones, and renames are
checked as both the old and the new path. Demo scenario `03-edits-tests`
shows a session whose tests all pass being rejected for editing the tests.

### 4. Least-privilege permissions

Grant what the task needs, and nothing it might need.

- **MUST** declare every program verification may run. The harness refuses a
  contract whose `command` check uses an undeclared program.
- **MUST NOT** use shell strings for checks. `argv` lists only; the harness
  never invokes a shell.
- **MUST NOT** require credentials, network access or paid services for
  verification of ordinary changes.
- **SHOULD** run agents with the narrowest tool permissions the host offers
  (read-only for review sessions, write access limited to the workspace for
  implementation sessions).

*Enforced by:* `permissions.allowed_commands` in `harness/contract.py`.

### 5. One-writer repository ownership

Two writers on one checkout produce changes nobody fully understands.

- **MUST** have exactly one writer per repository checkout at a time, named
  in the contract's `roles.writer`.
- **MUST NOT** let two sessions edit the same files concurrently. Parallel work
  happens in separate repositories or on separate, non-overlapping contracts
  integrated one at a time.
- **MUST** keep the reviewer distinct from the writer.

*Enforced by:* contract validation rejects `writer == reviewer`.

### 6. Dependency management

Every dependency is code you did not review, running with your permissions.

- **MUST NOT** add a dependency, including an "optional" `try: import x`,
  without a contract that allows it.
- **SHOULD** prefer the standard library for small tasks.
- **MUST** pin and record any dependency that is approved, and say why it was
  needed.

*Enforced by:* the `python_imports` check (AST-based, so it sees imports
inside functions and `try` blocks). Demo scenario `05-undeclared-dependency`.

### 7. Automated testing

Tests are how the next session knows what this one meant.

- **MUST** write the acceptance tests before, or independently of, the
  implementation, and **MUST NOT** let the implementation's writer edit them.
- **MUST** include negative cases: invalid input, missing files, timeouts,
  permission errors.
- **MUST** make sure tests actually ran. "OK" from zero tests is a false pass,
  which is why criteria use `expect_output_regex: "Ran [1-9][0-9]* tests?"`.
- **SHOULD** check that a test fails when the behaviour is broken. The demo's
  `02-regression` scenario does this for AC-3.

### 8. Independent verification

The writer's own report that the work is done is a claim, not evidence.

- **MUST** verify with a tool or person that did not write the change.
- **MUST** read the contract from the revision the session started from, not
  from the working tree. Otherwise a writer can edit the rules it is judged by.
- **MUST** treat "the checks passed" as necessary, not sufficient. A pass
  verdict is followed by human review.

*Enforced by:* `harness/verify.py` loads the contract from `--base` and fails
the verdict if the working-tree copy differs. Demo scenario
`04-tampers-contract`.

### 9. Evidence collection

If it is not recorded, it did not happen, and a report nobody can check is
just another claim.

- **MUST** record what was run, where, against which revision and with what
  result: command, exit code, output hashes, an output excerpt, contract hash,
  HEAD and base commits, and a hash of every changed file.
- **MUST NOT** put secrets or machine-specific paths in evidence. The harness
  redacts secret values and replaces local paths with `<repo>` and `~`.
- **MUST NOT** report a result you did not observe. "Should pass" is not a
  test result.

*Implemented by:* `evidence.json` / `evidence.md` from `python -m harness verify --out`.

### 10. Failure handling and corrective iterations

Failures are information. Hiding them throws that information away.

- **MUST** report failures as failures, with the output that shows why.
- **MUST** fix the cause, not the check. Weakening a test, raising a timeout or
  deleting a criterion to get a pass is a scope violation, not a fix.
- **MUST** distinguish `fail` (ran, expectation not met) from `error` (could
  not run: timeout, missing program). Neither counts as a pass.
- **SHOULD** cap corrective iterations (for example, three) and then hand back
  to a human with a clear account of what was tried.

### 11. Session checkpoints and handoffs

Sessions end; context windows fill up; people switch tasks. Work must survive that.

- **MUST** write a handoff at the end of every session and at natural
  checkpoints, covering: repository identity, current assignment, completed
  work, verification status, outstanding issues, decisions, risks and the next
  recommended action.
- **MUST** base the verification section on evidence, not memory.
- **SHOULD** make the next action a single, concrete step.

*Implemented by:* `python -m harness handoff`. The next action is derived from the
evidence in a fixed priority order: leaked secret, contract tampering, scope
violation, failing checks, missing scope check, review. See
[`templates/session-handoff.md`](templates/session-handoff.md).

### 12. Controlled integration

Merging is a decision, not a side effect of finishing.

- **MUST NOT** integrate a change whose verdict is not `pass`.
- **MUST NOT** integrate without a recorded independent review
  ([`templates/independent-review.md`](templates/independent-review.md), or
  `python -m harness review`).
- **SHOULD** integrate one contract at a time and re-verify after each.
- **MUST NOT** rewrite published history, force-push shared branches or
  backdate commits.

### 13. Security and secret management

- **MUST NOT** commit credentials, tokens, private keys or personal data, not
  even "temporarily".
- **MUST** treat any secret that reached a commit, a log or a model's context as
  compromised and rotate it. Deleting the line is not enough.
- **MUST** run a secret scan as an acceptance criterion. The built-in scanner
  is a guard rail; use a dedicated scanner as well for anything that matters.
- **MUST NOT** place secrets in test fixtures. Build credential-shaped test
  strings at runtime (see `tests/test_secrets.py`).

*Enforced by:* the `secret_scan` check. Demo scenario `06-leaks-secret`, whose
handoff begins with **STOP**.

### 14. Human accountability

Agents write code; people are accountable for what ships.

- **MUST** name a human reviewer in every contract (`roles.reviewer` must be
  `human:...`; the harness rejects anything else).
- **MUST** leave publication, releases, permission changes, credential handling
  and any irreversible action to a human decision.
- **MUST** be transparent about how work was produced. This repository's
  provenance is in [`docs/provenance.md`](docs/provenance.md).

---

## Quick reference for a session

```text
1. Read: the contract, the files in its `context`, this file.
2. Confirm: objective, scope, criteria, out-of-scope. Ask if anything is unclear.
3. Note the base revision: git rev-parse HEAD
4. Implement inside scope.allowed_paths only.
5. Verify: python -m harness verify <contract> --base <rev> --out evidence
6. On fail: fix the cause (not the check), re-verify. Max three iterations.
7. Hand off: python -m harness handoff <contract> --base <rev> --report evidence/evidence.json --notes notes.json
8. Stop. Integration is the reviewer's decision.
```
