# Contributing

Thanks for your interest. This repository practises what it describes, so
contributions follow the same workflow as everything else in it.

## Before you start

1. Read [AGENTS.md](AGENTS.md). It applies to human contributors too.
2. For anything beyond a typo, open an issue describing the objective, the
   acceptance criteria and what is out of scope. Use
   [templates/implementation-contract.md](templates/implementation-contract.md)
   as a guide. Agreeing on the contract first saves rework.

## Making a change

```bash
git switch -c my-change
BASE=$(git rev-parse HEAD)
# ... make the change, with tests (including at least one negative case) ...
python -m unittest discover -s tests -v
python -m harness verify contracts/C-000-repository-self-check.json --base "$BASE" --out evidence
```

The verdict must be `PASS`.

## Pull requests

Include in the description:

- the objective and the acceptance criteria you used;
- the verification output (the `verdict` line and any failures you fixed);
- whether an AI coding agent wrote any of the change, and how you reviewed it.
  AI-assisted contributions are welcome; undisclosed ones are not.

Pull requests must not:

- add third-party dependencies (the harness is standard-library only);
- weaken, skip or delete an existing test or check;
- modify `contracts/`, `examples/semver/tests/` or `.github/workflows/` unless
  that is the agreed purpose of the change;
- include credentials, personal data or machine-specific configuration.

## License

By contributing you agree that your contribution is licensed under the
[MIT License](LICENSE).
