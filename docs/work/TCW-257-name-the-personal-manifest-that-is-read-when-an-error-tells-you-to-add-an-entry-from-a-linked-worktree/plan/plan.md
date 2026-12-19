# Plan — Name the personal manifest that is read in a linked worktree

One agent, on the branch `fix/lookup-messages`, which holds TCW-149, 162, 170, 172, 173, 187 and 257. The numbers after a step are the criteria it covers.

## Steps

1. **The words (1 to 3).** `tcw/store/project.py`, `tcw/provision.py`. Tests in `tests/test_manifest_worktree.py`.
2. **The whole suite**, as CI runs it, with bare `pytest`.

New tests are also run against the code before the change, where they must fail.

## Documentation Sync

- `docs/changelogs/upcoming/TCW-257-name-the-personal-manifest-that-is-read-when-an-error-tells-you-to-add-an-entry-from-a-linked-worktree.md` and `docs/release-notes/upcoming/TCW-257-name-the-personal-manifest-that-is-read-when-an-error-tells-you-to-add-an-entry-from-a-linked-worktree.md`. It is a fix a user can see, so both files are written.
- `docs/guide/multi-repo.md` already says which file is read in a worktree; checked, and changed only if it gives the same advice.
- No other entry fires: no configuration key, skill or example changes.

## Verification

By hand, the scenarios of the QA plan with the checkout's own `tcw`.
