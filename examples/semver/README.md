# Example: semver library (contract C-001)

A small, real piece of software built under an implementation contract. It is
the subject of the harness demo, not the point of the repository: it is small
enough to read in one sitting and precise enough to test thoroughly.

- **Contract:** [`contracts/C-001-semver-library.json`](../../contracts/C-001-semver-library.json)
- **Acceptance tests (fixed before implementation):** [`tests/test_semver.py`](tests/test_semver.py)
- **Implementation (the only file the writer may change):** [`semver.py`](semver.py)

## Behaviour

Parses [Semantic Versioning 2.0.0](https://semver.org/spec/v2.0.0.html)
strings and orders them by SemVer precedence.

```console
$ python examples/semver/semver.py sort 1.10.0 1.2.0 1.2.0-rc.1 1.2.0-rc.10 1.2.0-rc.2
1.2.0-rc.1
1.2.0-rc.2
1.2.0-rc.10
1.2.0
1.10.0
$ python examples/semver/semver.py compare 1.0.0+build.1 1.0.0
0
$ python examples/semver/semver.py compare 1.0 1.0.0
error: invalid semantic version: '1.0'
```

```python
>>> import semver
>>> semver.parse("1.0.0-alpha.1+exp.sha.5114f85")
Version(major=1, minor=0, patch=0, prerelease=('alpha', 1), build=('exp', 'sha', '5114f85'))
```

## Design notes

- Strict parsing: no leading `v`, no surrounding whitespace, ASCII digits only.
- `==` compares every field including build metadata; `<` / `>` and
  `compare()` follow precedence, which ignores build metadata. So
  `1.0.0+a != 1.0.0+b`, yet neither is less than the other.
- Standard library only (enforced by acceptance criterion AC-6).

## Out of scope

Version ranges (`^1.2`, `>=1.0 <2.0`), `v` prefixes and packaging, as recorded
in the contract.

## Run the tests

```bash
python -m unittest discover -s examples/semver/tests -v
```
