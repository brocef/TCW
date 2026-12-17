# Implement round 3

Answers review round 2 (`review/round-2.md`), by hand on `fix/windows-442`.

## What was done

1. **Finding 1, accepted.** `_rename_in` (`tcw/store/fs.py`) removes the empty
   folder with `remove_empty_folder`, not with `os.rmdir`, before moving a
   fetched clone onto it on Windows. A read-only empty folder is now replaced,
   as POSIX `rename` replaces it whatever its mode.
   - New test: `test_a_rename_in_replaces_an_empty_read_only_folder`. Before
     the fix it was red with `PermissionError: [WinError 5] Access is denied`.
   - Changelog: the fetch case is added to the Fixed entry.
   - The `os.rmdir` calls still under `tcw/` were re-read. `object_folders.py`
     line 780 removes a folder the same call just created, and
     `fs.py` line 4803 is the POSIX-only branch of `_remove_clone`.
2. **Finding 2, documented, not changed.** `retry_read_only`'s docstring now
   says that on Windows, clearing the attribute of a file with another hard
   link leaves the surviving link writable.
   - Skipping the retry when `st_nlink > 1` would bring back TCW-230's
     failure: a clone made from a local path hard-links its objects, so
     removing it would stop at the first one.
   - Putting the attribute back afterwards needs a name for the file, and the
     only one known here is the name just deleted.
3. **Finding 3, accepted.** The blank lines in
   `tests/work/test_init_provision.py` and `tcw/removal.py` are fixed, and
   `__import__("sys")` gave way to module imports of `os`, `stat` and `sys`.

## Tests

Run just now, on Windows 11, at 740a585b: `pytest -n 10 -q -p no:cacheprovider`
gave **10023 passed, 196 skipped, 0 failed**. The run at 89022a69, which adds
TCW-237, 242 and 243, is below in the other items' rounds.

## What the plan or spec got wrong

- **The spec's site list, and round 2's sweep, both missed `_rename_in`.** Its
  `os.rmdir` removes a folder the caller checked was empty, not one the call
  made, so it is a delete of something the user has.

## Records changed

None.

## Rejections answered

`review/round-2.md`: finding 1 is fixed. Finding 2 is documented, for the
reason above. Finding 3 is fixed.

## Autonomous decisions

- **Finding 2: skip, restore or document.** I read the code myself; the Mac
  was paused, and no second advisor was run, since `codex exec` costs money.
  Skipping the retry for a linked file breaks TCW-230's local-clone case.
  Restoring the attribute is impossible once the known name is gone. So I
  documented it.
