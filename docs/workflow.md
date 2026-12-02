# Workflow: one contract, end to end

This walks through the lifecycle of contract C-001 (the semver example) with
the actual commands. The same steps apply to any contract.

## 1. Discover requirements and write the contract (human)

Start from [`templates/implementation-contract.md`](../templates/implementation-contract.md)
and [`templates/acceptance-criteria.md`](../templates/acceptance-criteria.md).
Turn each acceptance criterion into a check, then validate the JSON:

```bash
python -m harness validate contracts/C-001-semver-library.json
```

```text
OK C-001: Semantic version parsing and precedence library
  writer=agent:implementation-session reviewer=human:alan
  7 acceptance criteria, 1 allowed path pattern(s), sha256=…
```

## 2. Write the acceptance tests before the implementation (human or a separate session)

For C-001 these are [`examples/semver/tests/test_semver.py`](../examples/semver/tests/test_semver.py),
one `TestCase` class per criterion. They are listed in `scope.forbidden_paths`,
so the implementation session cannot edit them.

## 3. Commit and record the base revision

```bash
git add contracts/C-001-semver-library.json examples/semver/tests
git commit -m "Contract C-001 and acceptance tests"
git tag c001-start        # or note the output of: git rev-parse HEAD
```

## 4. Implementation session (writer)

Give the session the contract, the files in its `context` list and
[`AGENTS.md`](../AGENTS.md). The session may only change `examples/semver/semver.py`.

## 5. Verify (harness, independent of the writer)

```bash
python -m harness verify contracts/C-001-semver-library.json --base c001-start --out evidence
```

```text
AC-1   PASS   Valid SemVer 2.0.0 strings parse into typed components and round-trip to the same text
…
AC-7   PASS   No credentials or secrets are present in the example
scope  PASS
verdict PASS
```

`evidence/evidence.json` is the machine-readable record; `evidence/evidence.md`
is the same content for people.

## 6. Handle failures (writer, iterating)

On `FAIL`, read the "Failure details" section of `evidence.md`, fix the cause
inside the allowed scope, and re-run step 5. Never edit the tests or the
contract to get a pass: both are outside scope and the contract is read from
the base revision anyway.

## 7. Hand off (writer)

```bash
python -m harness handoff contracts/C-001-semver-library.json --base c001-start \
  --report evidence/evidence.json --notes notes.json --out HANDOFF.md
```

`notes.json` holds what only the session knows:

```json
{
  "completed": ["Implemented parse/compare/sort and the CLI"],
  "outstanding": [],
  "decisions": ["== includes build metadata; precedence ignores it"],
  "risks": ["Very long numeric identifiers are accepted (Python ints are unbounded)"]
}
```

## 8. Independent review (human)

```bash
python -m harness review contracts/C-001-semver-library.json --base c001-start \
  --report evidence/evidence.json --out REVIEW.md
```

The reviewer reads every file in the change manifest, works through the
checklist and records a decision.

## 9. Integrate (human)

Only after a `PASS` verdict *and* an approving review. Integrate one contract
at a time and re-run the repository self-check afterwards:

```bash
python -m harness verify contracts/C-000-repository-self-check.json --base <previous main> --out evidence
```

## Seeing it all at once

`python scripts/run_demo.py` performs steps 3 to 8 for six scripted sessions
(one compliant, five with different failure modes) in throw-away repositories,
and writes everything to `demo-output/`. Sample output from a real run is
committed in [`docs/sample-output/`](sample-output/).
