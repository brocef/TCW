# Implement round 3

Answers review round 2 (`review/round-2.md`), which rejected the item, by hand on `fix/windows-442`.

## What was done

1. **F1, accepted** (the fix is shared with TCW-243 round 2). In `tcw/process_tree.py`, `end` now runs `taskkill /F /T` before it ends the job.
   - Ending the job first killed the command itself, so `taskkill /T` then found no parent to follow. A process the command started before `contain` returned was never reached.
   - `prepare()` now loads `kernel32` before the command starts, so that `contain` takes a fraction of a millisecond, not about 8 ms. `generate._run` and `process_tree.run` call it before `Popen`.
   - New test: `tests/test_process_tree.py::test_end_reaches_a_child_started_before_the_job`. A command starts a child, and only then is the command contained, so the child is outside the job. With the old order the test was red: "the child (1120) started before the job outlived end()".
   - The reviewer's own reproduction, run again: a launcher-style `python.exe` under cmd, whose script starts a child, with a 3 s timeout. It raised `TimeoutExpired` after 3.1 s, not 8.1 s. The grandchild survived in 0 of 6 cold runs, against 7 of 8 before, and in 0 of 1 through `sh`.
2. **Finding 2 (AC4), accepted.**
   - With the Job Object, `test_a_grandchild_started_through_sh_does_not_survive_the_timeout_on_windows` goes red only when both `taskkill` and `contain` are removed, not when `taskkill` alone is. Its docstring now says so, and no longer says "`taskkill /T`".
   - AC4 as the spec wrote it ("goes red when `_kill_group`'s `taskkill` call is removed") stopped being true at round 2. It is recorded below.
3. **Finding 3, accepted.** `contain` now runs as the first line of `_run`'s guarded `try`, so a Ctrl-C during it reaches `_kill_group`.
4. **Changelog:** the Fixed entry says `taskkill /T` runs first, and why.

## Tests

Run just now, on Windows 11, at e56caa37: `pytest -n 10 -q -p no:cacheprovider` gave **10035 passed, 196 skipped, 0 failed**. Not run on macOS or Linux, since the Mac session is paused; nothing in this round changes a POSIX path.

## What the plan or spec got wrong

- **AC4's mutation.** Since round 2 there are two kill paths, each enough for a native grandchild, so removing `taskkill` alone no longer turns the round 1 test red. The MSYS test from round 2 and `test_end_reaches_a_child_started_before_the_job` now cover each path separately.
- **Round 2 said "a prototype ended every shape tried".** It did not try a child started before the job.

## Records changed

None.

## Rejections answered

`review/round-2.md`: F1 and findings 2 and 3 are fixed, and finding 4 needed nothing.
