# Provenance: how this repository was made

This repository was built through AI-assisted engineering, and it says so
because the subject of the repository is exactly that kind of work.

## Who did what

| Role | Who | What that covered |
|---|---|---|
| Direction and requirements | Alan Chu | The brief: purpose of the repository, the fourteen principles AGENTS.md had to cover, required files, operating boundaries (no secrets, no private code, no paid services, no fabricated claims), and the rule that nothing is published without his review and approval. |
| Implementation | Claude Code (an AI coding agent by Anthropic) | Proposed the design (contract format, verdict model, demo scenarios), wrote the harness, the example library, the tests, the demo and the documentation, and ran the tests. |
| Verification | Automated tests and CI, plus the harness verifying itself (`contracts/C-000-repository-self-check.json`) | Results are reproducible with the commands in the README. |
| Review and publication | Alan Chu | Reviewed the contents and test evidence and approved publication. |

## What this means for a reader

- Design choices in the code were proposed by the agent and accepted by Alan.
  Where you see a decision explained in a docstring or in
  [`architecture.md`](architecture.md), that explanation is part of what was
  reviewed.
- The demo's "sessions" are scripted file changes, not recordings of real
  agent sessions. No AI model is called anywhere in this repository.
- Test counts and results quoted in the README come from actual runs. Re-run
  them yourself; that is the point.
- Commit history starts on the date the repository was created. There is no
  backdated history.
