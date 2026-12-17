---
verdict: rejected
judges: 2
---

# Review round 2

A read-only review of `e50f2016..c1a9cb50` on `fix/windows-442`, by a reviewer subagent (`tcw:reviewer`) the Windows session dispatched: it shared none of the implementing context, edited no tracked file, and moved no ticket. The Mac session is paused. Checks run just now, on Windows 11: the full suite in the bare form CI uses and in `python -m pytest` form, each 10033 passed and 196 skipped, 0 failed (the TCW-241 race did not occur); `tcw validate`, 0/0/0; the documentation entries by hand (no Skill tool in a subagent). Not run: prettier (no local install in the subagent), and macOS and Linux, judged by reading.

## Criteria

- **AC1 to AC3, AC5: met.** Unchanged since review round 1; green in both suite runs.
- **AC4: met as a test, no longer true as written.** With `taskkill` stubbed out, `test_a_grandchild_started_through_sh_does_not_survive_the_timeout_on_windows` now passes, since the job ends the process. It goes red only with both `taskkill` and `contain` removed. Round 2 does not record this, and the test's docstring ("the whole tree is ended (`taskkill /T`)") is stale. Should-fix.
- **The QA finding (an MSYS `sleep` outliving the timeout): fixed through `sh`.** The new test passes. With `contain` made a no-op it is red ("returned 13.1s"), and with `TerminateJobObject` stubbed it is red ("13.2s"). By hand, a real `tcw work stage prompt plan` with `generate: sh slow.sh` and a 3 s timeout failed with the timeout in 3.56 s, and the sleep was gone.

## Findings

1. **F1, blocking: `end` cannot reach what escaped the job** (`tcw/process_tree.py`, `end`). It ends the job before `taskkill /T`. The job kill takes the root down first, and `taskkill /T` on a root that no longer exists finds nothing, so a process outside the job is never reached. The module docstring and TCW-243's spec both say the opposite. A child escapes the job when the command starts it before `contain` returns, and the first `contain` in a process takes about 7.8 ms, to import ctypes. Reproduced through the cmd fallback with a launcher-style venv `python.exe`, whose script starts a child, with a 3 s timeout: `TimeoutExpired` came after 8.1 s, and both processes were still running. A cold grandchild survived in 7 of 8 runs, and in 0 of 3 with the old taskkill-only kill, so this is a regression from 4.4.1 for `generate:` under the cmd fallback. With `taskkill /T` first and then the job: 3.1 s, and nothing left running. Through `sh` it did not reproduce (2 of 2), since `sh` starts far more slowly. Fix: `taskkill /F /T` first, then `TerminateJobObject`; optionally load `kernel32` before `Popen`.
2. **Should-fix.** AC4 and the test docstring, above.
3. **Nit.** `generate.py` line 251: `contain` sits between `Popen` and the guarded `try`, whose comment says the region starts right after `Popen`. A Ctrl-C during the first, cold `contain` skips `_kill_group`.
4. **Fine.** The `finally` and `except BaseException` order: `release` clears the attribute before closing, so nothing is closed twice.
