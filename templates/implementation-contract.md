# Implementation contract: <ID> <title>

> Write this before any implementation starts. Get it approved by the person
> who will review the result. Then encode it as JSON in `contracts/` and run
> `python -m harness validate contracts/<file>.json`.

## Objective

<One or two sentences: what must be true when this is done, and for whom.>

## Background and context

- Why this is needed now:
- Files the session must read first (→ `context`):
  - `AGENTS.md`
  - `<path>`
- Relevant constraints (platform, compatibility, performance):

## Roles

| Role | Name | Notes |
|---|---|---|
| Contract owner / approver | human:<name> | Approves changes to this contract |
| Writer (one only) | agent:<session> or human:<name> | The only one who edits files in scope |
| Independent reviewer | human:<name> | Must not be the writer |

## Scope

| Allowed paths (writer may change) | Forbidden paths (never, even if allowed above) |
|---|---|
| `<glob>` | `contracts/**` |
| | `<acceptance tests>` |
| | `.github/**` |

## Permissions

- Programs verification may run (→ `permissions.allowed_commands`):
- Network access needed: no / yes (why)
- Credentials needed: no. If yes, stop: redesign so verification does not need them.

## Dependencies

- Policy: standard library only / the following, pinned:
- Any addition requires a revised contract.

## Acceptance criteria

See [acceptance-criteria.md](acceptance-criteria.md). List IDs here:

- AC-1:
- AC-2:

## Out of scope

-

## Open questions (must be empty before the session starts)

-

## Approval

Approved by: __________ Date: __________ Base revision: __________
