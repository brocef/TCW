# Plan — Keep a hand-quoted "tcw-version" key as written when a state file is edited

One agent, on one branch with TCW-152.

## Steps

1. **The pattern (1 to 4).** `_VERSION_LINE` in `tcw/object_folders.py`. Tests in `tests/test_object_folders_layout.py` for the line itself, and through `tcw taxonomy set` in both layouts and `tcw work edit`.

The new tests are also run against the code before the change, where they must fail.

## Documentation Sync

- `docs/changelogs/upcoming/TCW-153-keep-a-hand-quoted-tcw-version-key-as-written-when-a-state-file-is-edited.md` and `docs/release-notes/upcoming/TCW-153-keep-a-hand-quoted-tcw-version-key-as-written-when-a-state-file-is-edited.md`: a user can see the change.

## Verification

By hand, the scenarios of the QA plan with the checkout's own `tcw`.
