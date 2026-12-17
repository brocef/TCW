---
verdict: accepted
judges: 1
---

# Review round 1

A read-only review of `fix/windows-442` at e50f2016 (`c6a42304..e50f2016`), by a reviewer subagent (`tcw:reviewer`) the Windows session dispatched: it shared none of the implementing context, edited no file, committed nothing and moved no ticket. The Mac session, which ran round 1, was paused by Brian. Its checks, run just now on Windows 11: the full suite with the bare `pytest -n 10` form review.md asks for, 10022 passed, 196 skipped, 0 failed (the TCW-241 race did not occur); the changed test files with `-rs`, 242 passed and 3 skipped, all three older tests; `tcw validate` from the worktree's source, 0/0/0; prettier on every changed document, clean; the documentation entries by hand (no Skill tool in a subagent), all answered. Not checkable here: macOS and Linux (WSL has no pytest); the POSIX paths were checked by reading and by simulation.

The Mac session's partial review (its round 1 for the other items) had no finding for this item, but did not finish. So this is this item's first round with a verdict.

## Criterion by criterion

- **AC1, met.** `test_with_no_sh_a_warning_is_printed_once`. The reviewer also checked it in a real process, with `PATH=/c/Windows/System32:/c/Windows`: two `shell_args` calls printed the warning once. With the normal `PATH`, `sh` was found and nothing was printed.
- **AC2 and AC3, met.**
- **AC4, met.** The new Windows test passes. Its red case was checked without editing any source: an ad hoc test swapped in a `subprocess` whose `run` skips `taskkill.exe`, and the real test then failed with "grandchild 26240, started through sh, outlived the timeout".
- **AC5, met.** Both documents say "and TCW then prints a warning that says so".

## Findings

None. The warning text matches the spec exactly.
