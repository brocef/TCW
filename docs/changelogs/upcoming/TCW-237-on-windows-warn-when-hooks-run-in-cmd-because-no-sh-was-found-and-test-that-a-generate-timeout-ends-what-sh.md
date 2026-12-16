## Added

- On Windows, when no `sh` is found on `PATH` or beside `git.exe`, so that
  hooks and `generate` commands run in cmd.exe, TCW prints a warning saying
  so to standard error, once per process (`_warn_no_sh` in
  `tcw/work/hooks.py`). A hook written for `sh` runs in cmd without failing
  and does something else, such as a `pre` hook whose `exit 3` after a `;`
  cmd never reaches (TCW-237).

## Internal

- `test_a_grandchild_started_through_sh_does_not_survive_the_timeout_on_windows`:
  a `generate` command run through Git's `sh` that times out leaves nothing
  running, since `_kill_group` ends the whole tree with `taskkill /T`
  (TCW-237).
