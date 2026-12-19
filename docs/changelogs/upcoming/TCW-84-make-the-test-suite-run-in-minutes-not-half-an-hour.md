## Internal

- `python scripts/run_tests.py` runs the test suite in several `pytest` processes at once, and CI runs it instead of `pytest`. It fails when a collected test reports no result (TCW-84).
