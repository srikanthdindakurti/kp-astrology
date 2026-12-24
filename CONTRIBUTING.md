# Contributing

Corrections are the most welcome contribution, above all a printed KP chart that this
package does not reproduce. You need not write any code:
[open an issue](https://github.com/srikanthdindakurti/kp-astrology/issues/new/choose) with
the book, the page and what it gives.

## Rules of the method

The package follows one method, K. S. Krishnamurti's own. A change to a rule needs a
source: the book and page, and if possible a worked example that can become a test.
Where teachers differ, his own books decide. Options for other schools are not planned for now.

## Code

```
git clone https://github.com/srikanthdindakurti/kp-astrology
cd kp-astrology
pip install -e ".[test]"
pytest
```

- Every fix comes with a test that fails without it.
- Tests compare results with a book, or with a calculation done separately from the
  package, not with the package's own earlier output.
- Changed results go into [CHANGELOG.md](CHANGELOG.md), so that people can tell why a
  chart looks different.

Contributions are accepted under the licence of the project, [AGPL-3.0](LICENSE).
