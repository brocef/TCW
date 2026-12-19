# Plan — Run the test suite in minutes

1. `scripts/run_tests.py`, with `tests/test_run_tests.py`: small suites for criterion 3, and that each file is in one group.
2. `.github/workflows/test.yml` runs it.
3. `CONTRIBUTING.md`, the review stage's instructions, and the changelog. No release note: nothing changes for users.
4. A timed run on an otherwise idle machine, the suite on Python 3.12 and 3.14, and CI's time after the push.
