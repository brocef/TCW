---
verdict: accepted
judges: 2
---

# Review round 2

A read-only review of `fix/windows-442` at e50f2016 (`c6a42304..e50f2016`), by a reviewer subagent (`tcw:reviewer`) the Windows session dispatched: it shared none of the implementing context, edited no file, committed nothing and moved no ticket. The Mac session, which ran round 1, was paused by Brian. Its checks, run just now on Windows 11: the full suite with the bare `pytest -n 10` form review.md asks for, 10022 passed, 196 skipped, 0 failed (the TCW-241 race did not occur); the changed test files with `-rs`, 242 passed and 3 skipped, all three older tests; `tcw validate` from the worktree's source, 0/0/0; prettier on every changed document, clean; the documentation entries by hand (no Skill tool in a subagent), all answered. Not checkable here: macOS and Linux (WSL has no pytest); the POSIX paths were checked by reading and by simulation.

## Criterion by criterion

- **AC1, met.** `test_the_write_back_commands_write_the_file_exactly` runs every path in real `cmd.exe` and real PowerShell 5.1.
  - The reviewer's own hostile paths also wrote exactly the file in both shells, and nothing else: `docs/%%/x.md`, `docs/x%/%y/z.md`, `docs/!PATH!/x.md`, `docs/^%PATH^%/x.md`, `docs/$(calc)@(1){a}#b/--%/x.md`, ``docs/`n`$x/y.md``, `docs/%CD%=%=C%/x.md`, `docs/%PATH~0,3%/x.md`, curly double quotes, dashes, and `docs/end%/x%.md`.
  - So did a Python whose own path was hostile: `…\v 50%USERNAME% & ^ 'q' !x!\Scripts\python.exe`.
- **AC2, met for cmd. For PowerShell, the deviation is right.** Windows PowerShell 5.1 cannot pass an argument that ends in `\`, and doubling the `\` would break PowerShell 7.3 and later. No write-back argument ends in `\`. The criterion was a defect in the spec, as implement round 1 records.
- **AC3, met.** The advice names both shells, and "with '& ' before it" is absent.
- **AC4, met.**
  - The pin test passes.
  - The reviewer also imported `execute` from c6a42304 and from the branch, with `os.name='posix'`, and hashed `_written` over 5 paths × 2 phases. The two sha256 hashes are identical.
- **AC5, met.**
- **Deviations judged right:**
  - `"%"` rather than `"^%"`;
  - `!` documented rather than refused. The reviewer confirmed the gap: `a !OS! b` comes through unchanged by default, and becomes `a Windows_NT b` under `/V:ON`.

## Findings

1. **Nit.** `_python_text` writes `"` as it is, so "no `"`" holds only because a Windows file name cannot hold one. Escaping it as `\x22` would be free hardening. Not required.
