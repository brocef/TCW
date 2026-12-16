---
verdict: accepted
judges: 2
---

# Review round 2

A focused multi review of implement round 2 (`3124a8b6..bc55a4c5`), run by the Mac session under Brian's instruction of 2026-12-16. It checked the round-1 findings, not a fresh full review. Three sources: my own reading of the delta and test runs on macOS; Codex (`codex exec`, header `sandbox: read-only`, tree unchanged, four targeted questions); and the round-1 findings as the checklist. On macOS at `bc55a4c5`:
- the test files the round changed gave 580 passed, 3 skipped;
- the full suite, run bare, gave 9998 passed, 135 skipped, exit 0;
- every `.py` in tests, tcw, scripts and evals compiles under `-W error`;
- `tcw validate` gave 0/0/0.

The Windows session reports the full Windows suite at 9937 passed, 0 failed.

## Round-1 findings

All five blocking findings are answered. `SECONDS + 4`, with a test at 2.6 s that goes red with `+2`. Codex measured a minimum of at least 3 s. `WRITTEN` names each system's shell. `for_command_prompt` escapes `& | < > ^` outside cmd's quotes, and Codex confirmed that it adds carets exactly there and that macOS/Linux output is still `shlex.join`. A new Windows test for a link written with `/` and a self-loop goes red without the walk fix. The `_rm` gap is in S-12. The lows are folded in: the drive check is an ASCII letter only (confirmed by Codex), plus the store-location documents and the ELOOP comment.

## Left for separate changes

As round 1 recorded:
- a Windows test that a `generate` timeout kills what `sh` started;
- a warning when hooks fall back to cmd.exe;
- CONTRIBUTING's note on running the suite on Windows.
