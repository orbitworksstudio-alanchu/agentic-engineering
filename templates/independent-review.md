# Independent review: <contract ID> <title>

> The reviewer must not be the writer. Generate a pre-filled version with
> `python -m harness review <contract> --base <rev> --report evidence/evidence.json`.

Reviewer: human:<name>  Writer: <writer>  Date:

## Evidence on record

- Verdict and time:
- HEAD commit reviewed:
- Contract SHA-256 (must match the approved contract):
- Scope result:

## Files read in full

- [ ] `<path>` (sha256 prefix)

## Checklist

- [ ] I re-ran verification myself, or confirmed the evidence matches the HEAD above.
- [ ] Each acceptance criterion tests what its description claims.
- [ ] Tests include negative cases and fail on a plausible bug (try one).
- [ ] No check was weakened, skipped or deleted.
- [ ] No new dependency, network access or permission without approval.
- [ ] Errors are handled and messages are understandable.
- [ ] Documentation matches the implementation.
- [ ] Nothing secret, personal or machine-specific is in the diff or the evidence.
- [ ] I understand the change well enough to maintain it.

## Findings

| # | Severity (blocker / should fix / nit) | Location | Finding |
|---|---|---|---|
| 1 | | | |

## Decision

- [ ] Approve for integration
- [ ] Request changes
- [ ] Reject (explain)

Signed off by: __________
