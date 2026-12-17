---
verdict: rejected
judges: 1
---

# Review round 1

A multi review of implement round 1, run by the Mac session ("Work backlog triage"), on `fix/windows-442` at c52207cc. Brian paused all work on the Mac before it finished: Codex had run (read-only, its verdict "merge after fixes"), and the local model (`bllm`) was stopped before it finished. The Mac session sent its findings so far to the Windows session, which records them here verbatim in substance; each was checked against the code by the Mac session, and again by the Windows session before acting on it. macOS full suite at c52207cc: 10014 passed, 188 skipped, 0 failed.

## Findings that belong to this change

1. **`for_powershell` doubles only the ASCII `'`** (Codex; the Mac session accepts it). PowerShell also takes U+2018, U+2019, U+201A and U+201B as single quotes, so a path such as `C:\O’Brien` breaks the command. Double those too.
2. **`!VAR!` under delayed expansion** (Codex, low). In a cmd started with `/V:ON`, or with delayed expansion turned on in the registry, `!VAR!` in a path is expanded even inside quotes. Off by default: refuse `!`, or say so.
3. **A lone surrogate in a path** (Codex, nit) reaches the `python -c` program unescaped and breaks it. Escape non-BMP and surrogate characters in `text()`.

## Not checked

The local model's review did not finish.
