---
verdict: accepted
judges: 2
---

# Review round 2

A read-only review of `c1a9cb50..d43de403` on `fix/windows-442` (code at e56caa37), by the same reviewer subagent (`tcw:reviewer`) as the round before, re-checking the answers to its findings. It edited no tracked file and moved no ticket. Checks run just now, on Windows 11: the full suite in the bare form CI uses, 10035 passed and 196 skipped, 0 failed (the TCW-241 race did not occur); `tcw validate`, 0/0/0. Not run: prettier (not installed in the subagent), and macOS and Linux, since nothing in this round changes a POSIX path.

## Criteria

AC1 to AC5 met, as in review round 1; the new code does not change that evidence. The Design's promise of a `taskkill /T` fallback is now true.

## Review round 1's findings

1. **F1, answered.** `end` runs `taskkill /F /T`, then `TerminateJobObject`, then `proc.kill()`, and `prepare()` runs before `Popen` in `run()` and `generate._run`. The reproductions, run again: a venv `python.exe` under cmd raised `TimeoutExpired` after 3.1 s, and nothing survived; the cold grandchild via cmd survived in 0 of 3 runs, and a launcher passed directly in 0 of 2. The order fixes F1 by itself: with `prepare` made a no-op, `TimeoutExpired` came at 3.1 to 3.4 s over 3 runs, and nothing survived. Each kill path keeps its own test: with `contain` made a no-op, the MSYS `generate` test was red at 13.1 s and the hook test at 8.1 s; with `TerminateJobObject` stubbed, 13.2 s and 8.2 s. `test_end_reaches_a_child_started_before_the_job` is red with the old order and with the job alone ("the child … outlived end()").

## Findings

None. Pre-existing, not this change: on Python 3.12 on Windows a `KeyboardInterrupt` during `communicate` arrives only when the wait ends, which is CPython's behaviour.
