## Internal

- `tcw.work.fs_backend.today()` is the one place the filesystem backend asks
  the date it names a new item's folder with; `FsWorkBackend` calls it each
  time unless given its own `today`.
- `tests/day.py` holds the day the test run started (`TODAY`), and an
  autouse fixture in `tests/conftest.py` gives it to every command run in the
  test process, so a run that crosses midnight no longer fails 23+ date tests.
  Tests that run `tcw` as a separate process take the day from the command's
  output and check it against the days the call ran across (`days_across`).
  No test computes its own `date.today()` any more.
