---
verdict: accepted
judges: 1
---

# Review round 1

A multi review of implement round 1 (`1407b11a`), run by the Mac session under Brian's instruction of 2026-12-16. Three sources: my own reading of `scripts/session_bootstrap.sh` and its test; Codex (`codex exec`, header `sandbox: read-only`, tree unchanged, five bounded questions, verdict DONE); and the local model (`bllm`, one slice with the same questions). Every finding was checked against the code.

## What holds

- Off Windows nothing changes. A script, shim or symlink starts with `#!`, never `MZ`, so the old branch still runs (Codex question 1).
- After `cygpath -u`, `/c/.../python.exe` and `/c/.../python3.13.exe` match the existing pattern `/*/python[0-9.]*`, because `.` is in its character class.
- The path is quoted wherever it is used, so `$`, backticks and `'` in it stay literal (Codex question 4).
- The new test goes red on Windows when the `MZ` branch is removed (Codex question 5, and the implement round's own mutation check). It is skipped elsewhere, which is right: it needs `cygpath`.

## Low, fold in

- `pythonw.exe` is accepted by the `grep` but refused by the `case` pattern, so the bootstrap would not upgrade (Codex and the local model). `tcw` is a console script, so its launcher names `python.exe`. Still, make the two agree: drop `w` from the `grep`, or add `/*/pythonw[0-9.]*` to the `case`.
- The `grep` takes the first `#!"C:\...python.exe` text anywhere in the binary, and accepts an opening quote that is never closed (Codex). pip, pipx and uv launchers put their interpreter line just before the zip archive. Anchoring to the last match (`tail -n 1`), or to the line followed by the archive, would rule out stray text earlier in the binary.
