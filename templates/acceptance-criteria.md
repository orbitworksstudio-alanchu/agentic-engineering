# Acceptance criteria: <contract ID>

> Each criterion must be observable and checkable by someone other than the
> writer. If you cannot say how it will be checked, it is not a criterion yet.

## Writing good criteria

| Weak | Strong |
|---|---|
| Handles invalid input gracefully | `parse("01.0.0")` raises `ValueError`; the CLI exits 2 and prints `invalid semantic version` to stderr |
| Is well tested | Tests for AC-1..AC-5 exist, run (at least one test each) and pass |
| Is secure | No credential patterns in `src/**` (secret scan) |
| Has no unnecessary dependencies | `src/**` imports only `re`, `sys`, `typing` |

Rules of thumb:

- One behaviour per criterion; one criterion per test class or check.
- Include at least one **negative** criterion (what must be rejected or must fail).
- Check that something actually ran (`expect_output_regex: "Ran [1-9][0-9]* tests?"`).
- A criterion that cannot fail is not evidence. Try breaking the code once and
  confirm the criterion catches it.

## Criteria

| ID | Behaviour (observable) | Positive / negative | Check type | How it is checked |
|---|---|---|---|---|
| AC-1 | | positive | command | |
| AC-2 | | negative | command | |
| AC-3 | Only approved imports | constraint | python_imports | allowed: |
| AC-4 | No secrets | constraint | secret_scan | paths: |

## Mapping to JSON

```json
{
  "id": "AC-1",
  "description": "<behaviour, as above>",
  "check": {
    "type": "command",
    "argv": ["{python}", "-m", "unittest", "discover", "-s", "<tests dir>", "-k", "TestAC1"],
    "timeout_s": 60,
    "expect_output_regex": "Ran [1-9][0-9]* tests?"
  }
}
```
