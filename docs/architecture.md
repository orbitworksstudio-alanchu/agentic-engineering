# Architecture

## Problem

A coding agent can produce a plausible change faster than a person can check
it. "The agent says the tests pass" is a claim. What a reviewer needs is:

1. the rules the change was supposed to follow, fixed *before* the work began;
2. a check of the change against those rules, by something other than the writer;
3. a record of that check that can be read without re-running it.

The harness provides those three things for a single repository, with no
model calls, no network and no third-party dependencies.

## Flow

```text
  human                     writer session                 harness                       human
  ─────                     ──────────────                 ───────                       ─────
  write contract  ──┐
  write acceptance  │
  tests             │
  commit + note ────┴──► base revision ──► implement inside ──► verify --base REV ──► evidence.json
  base revision                            allowed paths          │                   evidence.md
                                                                  │                       │
                                                                  ├─ contract from REV    │
                                                                  ├─ scope (git diff)     │
                                                                  ├─ acceptance criteria  │
                                                                  └─ change manifest      │
                                                                                          ▼
                                            handoff.md ◄── handoff ◄────────────── verdict
                                            review.md  ◄── review                     │
                                                                                      ▼
                                                                        independent review ──► integrate
                                                                        (human decision)       or not
```

## Components

| Module | Responsibility | Key decisions |
|---|---|---|
| [`harness/paths.py`](../harness/paths.py) | Normalize repository-relative paths; small glob dialect | Absolute paths and `..` are rejected, so a contract cannot reach outside the repository. `*` never crosses `/`; `**` does. |
| [`harness/contract.py`](../harness/contract.py) | Parse and strictly validate contracts | Collects *all* problems in one pass. Unknown keys are errors (a typo such as `acceptence_criteria` must not silently disable checks). Reviewer must be `human:`; writer must differ from reviewer; command programs must be declared. |
| [`harness/scope.py`](../harness/scope.py) | Discover the change set with git; compare it to scope | Change set = committed + staged + unstaged + untracked-not-ignored since base. `--no-renames`, so both sides of a rename are checked. Forbidden beats allowed. |
| [`harness/checks.py`](../harness/checks.py) | Run acceptance criteria | `argv` only, never a shell. `{python}` resolves to the running interpreter. Three outcomes: pass / fail / error. A check that verified nothing (no files matched, zero tests ran) is not a pass. |
| [`harness/secrets.py`](../harness/secrets.py) | Credential-pattern scanner | Findings never include the matched value. Binary/oversized files are reported as skipped rather than silently ignored. |
| [`harness/verify.py`](../harness/verify.py) | Orchestrate a verification; build and render evidence | Contract is read from the base revision. Verdict is `pass`, `fail` or `incomplete` (no base, so scope unchecked). Output is sanitized of local paths. |
| [`harness/handoff.py`](../harness/handoff.py) | Session handoff and review checklist | Verification facts come from evidence; narrative comes from a validated notes file. One next action, chosen by fixed priority. |
| [`harness/cli.py`](../harness/cli.py) | `python -m harness ...` | Exit codes: 0 pass, 1 fail, 2 incomplete, 3 input error. |

## Contract format

```json
{
  "schema_version": 1,
  "id": "C-001",
  "title": "…",
  "objective": "…",
  "context": ["files the session should read first"],
  "roles": {"writer": "agent:…", "reviewer": "human:…"},
  "scope": {"allowed_paths": ["glob"], "forbidden_paths": ["glob"]},
  "permissions": {"allowed_commands": ["python"]},
  "dependencies": {"policy": "free text, recorded for the reviewer"},
  "acceptance_criteria": [
    {"id": "AC-1", "description": "…", "check": {"type": "command", "argv": ["{python}", "-m", "unittest"], "timeout_s": 60, "expect_exit": 0, "expect_output_regex": "Ran [1-9][0-9]* tests?"}},
    {"id": "AC-2", "description": "…", "check": {"type": "file_exists", "path": "…"}},
    {"id": "AC-3", "description": "…", "check": {"type": "secret_scan", "paths": ["glob"]}},
    {"id": "AC-4", "description": "…", "check": {"type": "python_imports", "paths": ["glob"], "allowed": ["re", "sys"]}}
  ],
  "out_of_scope": ["…"]
}
```

A complete, real example: [`contracts/C-001-semver-library.json`](../contracts/C-001-semver-library.json).

## Trust boundaries and what is *not* enforced

Being explicit about limits is part of the design.

- The harness runs the commands in the contract with the permissions of the
  user running it. `allowed_commands` limits *which programs a contract may
  name*; it is not a sandbox. Run untrusted changes in a disposable
  environment (a container or CI runner).
- Network access is not blocked by the harness. Contracts here simply never
  need it.
- Scope is checked on the *result*, not on every intermediate write. A session
  that edits a forbidden file and reverts it before verification passes the
  scope check. Host-level permissions (principle 4) cover that gap.
- The secret scanner knows a few common formats. It will miss others.
- `python_imports` checks Python files only, and only static imports
  (`importlib.import_module("x")` is not detected).
- Evidence files are not signed. Anyone with write access can edit them; their
  value comes from being reproducible (re-run `verify` at the recorded HEAD).
