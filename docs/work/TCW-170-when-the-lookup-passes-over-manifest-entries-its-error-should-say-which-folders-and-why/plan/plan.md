# Plan — Say which manifest entry the lookup passed over, and why

One agent, on the branch `fix/lookup-messages`, which holds TCW-149, 162, 170, 172, 173, 187 and 257. The numbers after a step are the criteria it covers.

## Steps

1. **The passed-over entries (1 to 3).** `tcw/store/project.py`, `_answer`. Tests in `tests/test_manifest_cousins.py`.
2. **The passed-over folder (4 to 6).** `tcw/store/project.py`, `_entry_answer`, `_not_here` and `passed_over_message`. Tests in `tests/test_manifest_worktree.py`.
3. **The whole suite**, as CI runs it, with bare `pytest`.

New tests are also run against the code before the change, where they must fail.

## Documentation Sync

- `docs/changelogs/upcoming/TCW-170-when-the-lookup-passes-over-manifest-entries-its-error-should-say-which-folders-and-why.md` and `docs/release-notes/upcoming/TCW-170-when-the-lookup-passes-over-manifest-entries-its-error-should-say-which-folders-and-why.md`. It is a fix a user can see, so both files are written.
- `docs/guide/multi-repo.md`, where the lookup and worktrees are described; the capability record.
- No other entry fires: no configuration key, skill or example changes.

## Verification

By hand, the scenarios of the QA plan with the checkout's own `tcw`.
