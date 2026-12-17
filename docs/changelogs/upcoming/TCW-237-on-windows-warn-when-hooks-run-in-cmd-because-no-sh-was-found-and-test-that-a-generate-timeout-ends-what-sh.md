## Added

- On Windows, when no `sh` is found on `PATH` or beside `git.exe`, so that
  hooks and `generate` commands run in cmd.exe, TCW prints a warning saying
  so to standard error, once per process (`_warn_no_sh` in
  `tcw/work/hooks.py`). A hook written for `sh` runs in cmd without failing
  and does something else, such as a `pre` hook whose `exit 3` after a `;`
  cmd never reaches (TCW-237).

## Fixed

- On Windows, a `generate` command that times out is ended with everything
  it started. It runs in a Job Object (`tcw/process_tree.py`): `taskkill /T`
  runs first, which reaches a process started before the job while its
  parent still runs, and then the job is ended. Before, `taskkill /T`,
  which follows parent ids, missed any MSYS program Git's `sh` started, such
  as `sleep`, `cat` or `grep`: the process that started it has exited, so
  its parent id names nothing. Such a program
  kept running, and it held the output pipes open, so `tcw` waited 10 s more
  for the two readers (TCW-237).

## Internal

- `test_a_grandchild_started_through_sh_does_not_survive_the_timeout_on_windows`:
  a `generate` command run through Git's `sh` that times out leaves nothing
  running, and
  `test_an_msys_program_a_script_started_does_not_survive_the_timeout_on_windows`:
  neither does a script's own MSYS `sleep` (TCW-237).
