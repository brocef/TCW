# Implement round 6

A check on Windows 11 with Claude Code 2.1.356, at `7b47fd21b`, by a session on that computer. Written by the lead session.

## What the check found

- The whole suite passes on Python 3.12 and 3.14: 11677 passed, 409 skipped. `tcw validate`: 0 errors.
- `scripts/test_mod.py` failed 393 tests, because the tests compared paths only in the form `/w/app`.
- One fault in the mod: folders were compared as text, so `/c/w/app`, as Git Bash writes `C:\w\app`, and the same name in other
  capitals counted as another folder. A move could then be judged by exit code 3 alone, and an old stage could stay.

## What changed

- `commands.ts`: in a project whose folder has a drive letter, capitals make no difference and `/c/` is `C:/`. `tcw.EXE` is
  recognised. Elsewhere nothing changes.
- The stand-ins for files in the tests take a path in either form.

## Checks

- On the Mac at `0c23be02c`: all 842 tests of the mod pass in one run. Earlier runs, under a heavy load from other work, had some that
  stopped at their limit of five seconds. Taking `/c/` out of the fix was noticed.
- On Windows at `0c23be02c`: all 842 pass, and the forms of one folder are told from other folders.
- Not done yet: the views in a live session on Windows.
