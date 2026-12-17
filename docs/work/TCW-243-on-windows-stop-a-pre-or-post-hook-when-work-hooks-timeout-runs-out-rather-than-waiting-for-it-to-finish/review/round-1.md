---
verdict: rejected
judges: 1
---

# Review round 1

A read-only review of `e50f2016..c1a9cb50` on `fix/windows-442`, by a reviewer subagent (`tcw:reviewer`) the Windows session dispatched: it shared none of the implementing context, edited no tracked file, and moved no ticket. The Mac session is paused. Checks run just now, on Windows 11: the full suite in the bare form CI uses and in `python -m pytest` form, each 10033 passed and 196 skipped, 0 failed (the TCW-241 race did not occur); `tcw validate`, 0/0/0; the documentation entries by hand (no Skill tool in a subagent). Not run: prettier (no local install in the subagent), and macOS and Linux, judged by reading.

## Criteria

- **AC1: met.** Reverting to `subprocess.run` by monkeypatch turns the test red: "returned 30.0s after a 1s timeout".
- **AC2: met through `sh`.** Both mutations turn it red ("8.1s"). The margin is thin against `< 8`, but the mutant's time is fixed: 3 s plus 5 s.
- **AC3: met.** A real `tcw work advance` with a hung `pre` hook and a 3 s timeout: exit 3 in 3.41 s, and the hook's sleep was gone.
- **AC4: met by reading.**
- **AC5: met.**
- **The Design's claim that `end` still reaches an escaped process: not met** (F1).

Checked on the Windows path of `run`:
- a hook that starts a program in the background on purpose returns at once, and the program outlives the move (no kill-on-close);
- no handle leak over 20 normal runs and 5 timeouts (136 handles before and after);
- the right `TimeoutExpired` is re-raised;
- `tcw` already in a job nests fine;
- `run` without `stdin` raises `TypeError`.

Not a finding: on Python 3.12 Windows a simulated Ctrl-C (`_thread.interrupt_main`) arrived only after `communicate` returned. `subprocess.run` shares that behaviour.

## Findings

1. **F1, blocking: `end` cannot reach what escaped the job** (`tcw/process_tree.py`, `end`). It ends the job before `taskkill /T`. The job kill takes the root down first, and `taskkill /T` on a root that no longer exists finds nothing, so a process outside the job is never reached. The module docstring and TCW-243's spec both say the opposite. A child escapes the job when the command starts it before `contain` returns, and the first `contain` in a process takes about 7.8 ms, to import ctypes. Reproduced through the cmd fallback with a launcher-style venv `python.exe`, whose script starts a child, with a 3 s timeout: `TimeoutExpired` came after 8.1 s, and both processes were still running. A cold grandchild survived in 7 of 8 runs, and in 0 of 3 with the old taskkill-only kill, so this is a regression from 4.4.1 for `generate:` under the cmd fallback. With `taskkill /T` first and then the job: 3.1 s, and nothing left running. Through `sh` it did not reproduce (2 of 2), since `sh` starts far more slowly. Fix: `taskkill /F /T` first, then `TerminateJobObject`; optionally load `kernel32` before `Popen`.
