---
verdict: rejected
judges: 2
---

# Review round 2

A read-only review of `fix/windows-442` at e50f2016 (`c6a42304..e50f2016`), by a reviewer subagent (`tcw:reviewer`) the Windows session dispatched: it shared none of the implementing context, edited no file, committed nothing and moved no ticket. The Mac session, which ran round 1, was paused by Brian. Its checks, run just now on Windows 11: the full suite with the bare `pytest -n 10` form review.md asks for, 10022 passed, 196 skipped, 0 failed (the TCW-241 race did not occur); the changed test files with `-rs`, 242 passed and 3 skipped, all three older tests; `tcw validate` from the worktree's source, 0/0/0; prettier on every changed document, clean; the documentation entries by hand (no Skill tool in a subagent), all answered. Not checkable here: macOS and Linux (WSL has no pytest); the POSIX paths were checked by reading and by simulation.

## What holds

AC1 to AC6 are met, each by its test. The reviewer also:

- ran the spec's reproduction by hand, with the file and the term folder both read-only: three `removed` lines, exit 0;
- ran a whole `tcw migrate` over a 3.x tree with every file and folder read-only. It passed on the branch, and failed on c6a42304 with `stopped: [WinError 5] … meta.yaml`;
- ran `removal.py` under Python 3.11, 3.13 and 3.14;
- tried read-only junctions: each junction was removed, and its target's attribute did not change.

AC7 (macOS and Linux unchanged) holds by reading: off Windows, every caller raises or collects the same exceptions as before.

## Findings that belong to this change

1. **Should-fix, older than this change: the sweep missed `_rename_in`** (`tcw/store/fs.py:4626`). On Windows it removes an empty folder with `os.rmdir(destination)` before moving a fetched clone onto it.
   - Repro: `_rename_in(p, None, 'staging', 'dest')` with an empty, read-only `dest` raised `[WinError 5] Access is denied`. POSIX `rename` replaces the folder whatever its mode.
   - Through `fetch_project` (`tcw/provision.py:461`), the fetch is refused with "could not move the clone into …".
   - Implement round 2's claim that every other site deletes only what the same call created is wrong for this one.
2. **Nit: a file with more than one hard link** (`tcw/removal.py`, `os.chmod(name, stat.S_IWRITE)`).
   - On Windows the read-only attribute belongs to the file, not to one of its names. Clearing it before deleting one link leaves the surviving link writable. On POSIX, deleting a link changes nothing about the other.
   - Repro: a read-only file outside the tree, hard-linked into it, then `remove_tree(tree)`. It printed `outside read-only after: False` on 3.11 to 3.14.
   - The realistic case is `git clone <local path>`, which hard-links `.git/objects`. Removing such a clone leaves the source repository's object files writable.
   - The old `_remove_clone` did the same. Skip the retry when `st_nlink > 1`, or record the limit.
3. **Nit, formatting.**
   - `tests/work/test_init_provision.py`: three blank lines before `test_init_moves_an_empty_store_whose_gitkeep_is_read_only`, one after, and an inline `__import__("sys")`.
   - `tcw/removal.py`: one blank line before `def retry_read_only`.
