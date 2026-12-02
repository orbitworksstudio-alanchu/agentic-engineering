# Security policy

## Supported versions

Only the latest commit on `main` is supported. This is a small portfolio and
teaching project, not production software.

## Reporting a vulnerability

Please report security issues privately through GitHub's
**Security → Report a vulnerability** form on this repository. Do not open a
public issue for a vulnerability, and do not include real credentials in a
report.

You can expect an acknowledgement within 7 days. This is a one-person student
project, so fixes are best-effort.

## Scope

Relevant reports include, for example:

- a way for a change to pass `verify` while violating its contract's scope;
- a way to make the harness execute a program the contract did not declare;
- evidence or handoff output that leaks a secret value or a local file path;
- path handling that lets a contract reach outside the repository.

## Known, documented limitations (not vulnerabilities)

These are described in [docs/architecture.md](docs/architecture.md#trust-boundaries-and-what-is-not-enforced):

- The harness is not a sandbox. Contract commands run with your permissions.
  Verify untrusted changes in a disposable environment.
- The built-in secret scanner covers a few common formats only.
- Evidence files are not signed.

## Handling secrets in this repository

- No credentials are needed to build, test or run anything here.
- Test fixtures build credential-shaped strings at runtime so that the
  repository itself never contains one.
- If a secret is ever committed, it must be treated as compromised and rotated.
  Removing it from the latest commit is not sufficient.
