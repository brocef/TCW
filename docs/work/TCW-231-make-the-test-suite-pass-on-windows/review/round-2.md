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

All three blocking findings are answered. `test_advance` compares the exact string again off Windows. The `test_store_bounds` coverage is answered by TCW-234's new link test. `shell_support`'s docstring is raw. The lows are folded in: the executable-bit check is back off Windows, scripts run by their shebang off Windows, `_posix_sh` is removed, the temporary folder is cleaned up, and the round's claim is corrected.

## Left for separate changes

As round 1 recorded:
- a Windows test that a `generate` timeout kills what `sh` started;
- a warning when hooks fall back to cmd.exe;
- CONTRIBUTING's note on running the suite on Windows.
