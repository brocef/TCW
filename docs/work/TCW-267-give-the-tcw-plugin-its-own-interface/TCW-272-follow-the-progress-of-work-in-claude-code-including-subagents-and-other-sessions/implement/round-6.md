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
- The views in a live session on Windows, at `0c23be02c`: the session on that computer reports that every view opens and draws correctly in Windows Terminal at 120x30, with Claude Code 2.1.356 and 2.1.357, in a project on files whose folder has a space in its name. It saw `/tcw-progress` (also with a second session, where each lists the other), `/tcw-questions`, and `/tcw-work-item` with an item, its documents and a wrong name. Escape closed the views it was used on. It found no fault of the plugin.
- It read the screens as text, so colors and the mark of the chosen line were not checked. Two inputs reached a real model by mistake; no file of the branch changed.
- Seen there: the first Tab lands on "r: read again", so the first document takes two Tabs. Claude's own Bash tool ran the installed `tcw` 4.4.2 while the view read the project with 4.5.0, which was first on the `PATH` at the start. It is not a fault of the plugin: see "Starting it on Windows" in the epic's handoff.
- Not tried on Windows: an item in hand, a running subagent, open questions, links, mintty, the form of the session's folder after `cd` in Git Bash, VS Code.
