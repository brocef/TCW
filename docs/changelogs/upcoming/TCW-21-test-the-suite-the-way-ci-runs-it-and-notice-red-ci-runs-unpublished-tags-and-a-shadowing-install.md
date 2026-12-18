## Internal

- `tests/test_suite_collects.py` collects the whole suite with the bare `pytest` program, as CI runs it, so a test module that imports only with `python -m pytest` fails before a push (TCW-21).
- `python scripts/cut_version.py --check` says whether the last finished CI run on `main` failed and which of the newest ten pushed version tags are not on PyPI, or why it could not ask (TCW-21). A cut prints the same notices and goes on.
