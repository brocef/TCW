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

The blocking findings are answered. `_git_install` accepts a folder only when the `git.exe` found is in its `cmd\`, `bin\` or `mingw64\bin\`, and the folder holds `cmd\git.exe` and an `sh.exe`, with tests that are mutation-checked. `work.md` has both required sentences. The lows are folded in. Codex's remaining finding is rejected: it needs `C:\cmd\git.exe` on `PATH` and a planted `C:\bin\sh.exe`, and whoever can add a `PATH` folder can already run anything. TCW has to trust `PATH`.

## Left for separate changes

As round 1 recorded:
- a Windows test that a `generate` timeout kills what `sh` started;
- a warning when hooks fall back to cmd.exe;
- CONTRIBUTING's note on running the suite on Windows.
