# Implement round 2

Answers review round 1 (`review/round-1.md`), by hand on `fix/windows-442`.

## What was done

1. **Finding 1, accepted.** `_remove_emptied` in `tcw/migrate/execute.py` now tries `folder.rmdir()`, as before. Only when that is refused does it call `retry_read_only(os.rmdir, …)`, the same shape as `_delete`, so the stop harness still sees `Path.rmdir`.
   - New test: `test_an_emptied_read_only_folder_is_removed_by_the_run`. Before the fix it was red with `PermissionError: [WinError 5]`.
   - **The sweep, run again.** I listed every `rmdir`, `unlink`, `os.remove`, `os.unlink`, `os.rmdir` and `rmtree` call under `tcw/`. Each other site deletes only a file or folder the same call just created, or is the POSIX-only branch of `_remove_clone`, or is the link in `_rm` (finding 7, rejected). This was the only one missed.
2. **Finding 2, accepted.** `remove_tree`'s `again` catches `OSError`, not `BaseException`, and the docstring says so.
   - New test: `test_an_interrupt_during_the_retry_is_never_handed_to_on_error`. It makes `os.chmod(…, S_IWRITE)` raise `KeyboardInterrupt`. Before the fix it was red: "DID NOT RAISE KeyboardInterrupt".
3. **Finding 7:** rejected, as the review rejected it. Nothing changed.
4. **Changelog:** `_remove_emptied` named under Fixed, and the `OSError`-only `on_error` under Internal.

## Tests

Run just now, on Windows 11, at e2a1db47: `pytest -n 10 -q -p no:cacheprovider` gave **10022 passed, 196 skipped, 0 failed**. The Mac session's macOS run at c52207cc, the round before: 10014 passed, 188 skipped, 0 failed.

## What the plan or spec got wrong

- **The spec's delete-site sweep (Design) missed `execute._remove_emptied`.** Its name differs from `object_folders.remove_emptied` by a single `_`, and the sweep listed only the latter.

## Records changed

None.

## Rejections answered

`review/round-1.md`: findings 1 and 2 are fixed, and finding 7 needed no change.
