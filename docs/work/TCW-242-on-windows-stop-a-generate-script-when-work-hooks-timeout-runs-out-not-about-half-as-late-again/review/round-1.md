---
verdict: accepted
judges: 1
---

# Review round 1

A read-only review of `e50f2016..c1a9cb50` on `fix/windows-442`, by a reviewer subagent (`tcw:reviewer`) the Windows session dispatched: it shared none of the implementing context, edited no tracked file, and moved no ticket. The Mac session is paused. Checks run just now, on Windows 11: the full suite in the bare form CI uses and in `python -m pytest` form, each 10033 passed and 196 skipped, 0 failed (the TCW-241 race did not occur); `tcw validate`, 0/0/0; the documentation entries by hand (no Skill tool in a subagent). Not run: prettier (no local install in the subagent), and macOS and Linux, judged by reading.

## Criteria

- **AC1: met.** The test passes. Loading the old `_run` (from e50f2016) in its place turns it red for the right reason: "stopped 6.3s after a 1s timeout". Nit: AC1 says "within 2 s", while the test and the plan use 2.5 s.
- **AC2: met.** Both suite runs are green.
- **AC3: met.** Through the CLI: 3.56 s, with the timeout error. Calling `_run` directly, the kill started at 3.079, 3.016 and 3.015 s, under the suite's load.
- **AC4: met.** The guide and `work.md` remain true.

POSIX is unchanged apart from the clock, by reading: `contain` returns at the platform check, `release` finds no job, and `_kill_group` still uses `killpg`.

## Findings

1. **Nit.** The 2 s in AC1 against the test's 2.5 s.
