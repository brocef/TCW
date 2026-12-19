# Plan — Check the whole tracked tree, ledgers included, for removed skill names

1. `tests/removed_names.py`: the table, with which of the names were skills that shipped with 3.x, which two tests use. `tests/skill_files.py`: `front_matter(path)`.
2. `tests/test_removed_names.py`: criteria 1 to 5. Each rule is also tried on a text of its own, so that the test shows that it can fail.
3. The three readers of front matter and the two lists use the shared modules (criterion 6).
4. Break each rule once and see the test that covers it fail. Run the changed tests on Python 3.12 and 3.14, and the full suite.

## Documentation

`tcw work docs`: no trigger fires. Nothing that runs, and no shipped text, changes.
