# Plan — Set the parent of an existing term with a command

One agent, on one branch with the other three of TCW-258, 164, 136 and 121. The numbers after a step are the criteria it covers.

## Steps

1. **The shared check (4).** `tcw/store/fs.py`: the loop check for both tree stores.
2. **The store and the command (1 to 6, 8).** `tcw/store/base.py`, `tcw/store/fs.py`, `tcw/taxonomy/cli.py`.
3. **The warning (7).** `tcw/object_folders.py`, and each test that quotes it.

New tests are also run against the code before the change, where they must fail.

## Documentation Sync

- `docs/changelogs/upcoming/TCW-121-tcw-taxonomy-move-into-a-term-leaves-its-parent-unset-and-no-command-sets-an-existing-term-s-parent.md` and `docs/release-notes/upcoming/TCW-121-tcw-taxonomy-move-into-a-term-leaves-its-parent-unset-and-no-command-sets-an-existing-term-s-parent.md`: a user sees the change.
- `docs/guide/taxonomy-and-capabilities.md`, `docs/guide/cli.md`, the taxonomy skills and the two records.

## Verification

By hand, the scenarios of the QA plan with the checkout's own `tcw`.
