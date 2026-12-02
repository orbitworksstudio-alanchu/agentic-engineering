# Provenance: how this repository was made

This repository was built through AI-assisted engineering, and it says so
because the subject of the repository is exactly that kind of work.

## Who did what

| Role | Who | What that covered |
|---|---|---|
| Direction and requirements | Alan Chu | The brief: purpose of the repository, the fourteen principles AGENTS.md had to cover, required files, operating boundaries (no secrets, no private code, no paid services, no fabricated claims), the choice of the MIT license, and the rule that nothing is published without his approval. |
| Design and implementation | Claude Code (an AI coding agent by Anthropic) | Proposed the design (contract format, verdict model, demo scenarios) and wrote the harness, the example library, the tests, the demo and the documentation. Alan approved the overall direction; the detailed design decisions were the agent's. |
| Verification | Automated tests, CI and the harness verifying itself (`contracts/C-000-repository-self-check.json`) | Run by the agent before publication and by GitHub Actions on every push. Results are reproducible with the commands in the README. |
| Publication | Alan Chu | Decided whether and when to publish. |

## What has not happened yet

- **Alan has not yet reviewed the implementation code line by line.** At
  publication, the evidence for the code's behaviour is the automated tests,
  CI and the self-check, not a human code review. This page will be updated
  when that review is done.
- The contracts name `human:alan` as reviewer. That is a role assignment for
  the workflow, not a record that a review took place.

## What this means for a reader

- Explanations of design decisions in docstrings and in
  [`architecture.md`](architecture.md) were written by the agent.
- The demo's "sessions" are scripted file changes, not recordings of real
  agent sessions. No AI model is called anywhere in this repository.
- Test counts and results quoted in the README come from actual runs. Re-run
  them yourself; that is the point.
- Commit history starts on the date the repository was created. There is no
  backdated history.
