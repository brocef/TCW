---
verdict: rejected
judges: 1
---

# Review round 1

A multi review of implement round 1, run by the Mac session ("Work backlog triage"), on `fix/windows-442` at c52207cc. Brian paused all work on the Mac before it finished: Codex had run (read-only, its verdict "merge after fixes"), and the local model (`bllm`) was stopped before it finished. The Mac session sent its findings so far to the Windows session, which records them here verbatim in substance; each was checked against the code by the Mac session, and again by the Windows session before acting on it. macOS full suite at c52207cc: 10014 passed, 188 skipped, 0 failed.

## Findings that belong to this change

1. **`tcw/migrate/execute.py:524`: `_remove_emptied` calls `folder.rmdir()` directly** (the Mac session and Codex). A read-only folder that migrate empties raises `PermissionError`, which `_finish` turns into `MigrateStopped`, so every re-run stops in the same place and the progress record stays. Route it through `remove_empty_folder`.
2. **`tcw/removal.py:70`: `remove_tree`'s `again` catches `BaseException`** (the Mac session and Codex, minor). A Ctrl-C during the retry goes to `on_error`, and `_remove_clone(keep_going=True)` then discards it and keeps deleting, where before it caught only `OSError`. Catch `OSError`.

## Rejected

- **`tcw/store/fs.py:1664`: `_rm` unlinks a symlink directly** (Codex). Rejected by the Mac session as out of scope: the read-only attribute on a link itself is rare, and the helper refuses links by design.

## Not checked

The local model's review did not finish.
