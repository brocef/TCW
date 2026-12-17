## Fixed

- `tcw.migrate.execute.check_after` no longer leaves a command open when called
  with none open (a library caller of `tcw.migrate.cli.run` or
  `follow_progress`).
  It ends the command it begins in that case, so later
  `FsProjectRegistry.open` calls and configuration reads in the same process
  read afresh instead of being served from the check's cache. Under
  `tcw migrate` nothing changes: the command was open, is restarted as before,
  and the CLI ends it. Nine migrate tests leaked a command this way (seven in
  `tests/migrate/test_stale_progress_advice.py`, two in
  `tests/migrate/test_migrate_execute.py`), which made five tests in
  `tests/test_project_lookup.py` fail when run after them.

## Internal

- `tests/conftest.py` gains an autouse guard, `_no_command_left_open`, that
  fails any test which leaves a `tcw` command open, and ends the command so
  the next test starts clean.
