---
verdict: accepted
judges: 3
---

# Review round 3

A read-only review of `e50f2016..c1a9cb50` on `fix/windows-442`, by a reviewer subagent (`tcw:reviewer`) the Windows session dispatched: it shared none of the implementing context, edited no tracked file, and moved no ticket. The Mac session is paused. Checks run just now, on Windows 11: the full suite in the bare form CI uses and in `python -m pytest` form, each 10033 passed and 196 skipped, 0 failed (the TCW-241 race did not occur); `tcw validate`, 0/0/0; the documentation entries by hand (no Skill tool in a subagent). Not run: prettier (no local install in the subagent), and macOS and Linux, judged by reading.

## Review round 2's findings

- **Finding 1 (`_rename_in`): answered.** `fs.py` line 4627 calls `remove_empty_folder`, and the new test passes. With `remove_empty_folder` swapped back to `os.rmdir` by monkeypatch, it is red with `PermissionError: [WinError 5]`. A probe: an empty read-only target is replaced, and a read-only target that is not empty is still refused (WinError 145), keeping its contents and its attribute.
- **Finding 3 (formatting): answered.**
- **Finding 2 (hard links): "document, not change" is acceptable for a nit, but one of its two reasons is wrong.**
  - Confirmed: `git clone <local path>` here gives read-only objects with `st_nlink` 2, so skipping the retry would break TCW-230.
  - Not true: "the attribute cannot be put back" (the round, and the docstring in `removal.py`). Windows 10 1809 and later can delete a read-only name without touching the attribute (`SetFileInformationByHandle` with `FileDispositionInfoEx`, `FILE_DISPOSITION_FLAG_IGNORE_READONLY_ATTRIBUTE | POSIX_SEMANTICS`). A probe deleted the link and left the other name read-only. The docstring should say "not done", not "cannot".

## Criteria

AC1 to AC6 met; the suite is green, and earlier rounds' evidence is unchanged by this diff. AC7 met by reading: the POSIX branch of `_rename_in` is untouched.

## Findings

1. **Nit.** `fs.py` 4632 to 4636: when the move fails after an empty read-only folder was removed, the folder is made again without its attribute (probe: `ro after: False`). Only on the failure path.
2. **Nit.** The release note does not mention the fetch onto an empty read-only folder; the changelog does.
3. **Nit.** The docstring wording above.
