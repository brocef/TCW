# Plan — Do not pass over a closed folder inside a store when converting, moving or removing records

One agent, on the branch `fix/small-messages`, shared with TCW-138, 140, 141, 156, 157 and 174.

## Steps

1. **The walk, validate and removal** (criteria 1, 4). `tcw/object_folders.py`: `Walk.closed`, `shape_problems`, `removal_blockers`; `tcw/store/fs.py`, `_blocked_removal`.
2. **The other commands** (criteria 2, 3). `tcw/convert_records.py`, `plan`; `tcw/rewrite.py`, `unreadable_records`.
3. **The second report** (criterion 5). `tcw/validate.py`, `_taxonomy_failure`.
4. **Tests** (criteria 1 to 6): `tests/test_closed_folders.py`, run on Python 3.12 and 3.14.
5. **The record**: `docs/capabilities/cli/validate-a-project/description.md`.
6. **The whole suite**, as CI runs it, with bare `pytest`.

The new tests are run against the code before the change too, and must fail there.

## Documentation Sync

- `docs/guide/linking-and-validation.md`: what `tcw validate` reports about a store.
- `docs/changelogs/upcoming/TCW-256-do-not-pass-over-a-closed-folder-inside-a-store-when-converting-moving-or-removing-records.md` and `docs/release-notes/upcoming/TCW-256-do-not-pass-over-a-closed-folder-inside-a-store-when-converting-moving-or-removing-records.md`.
- No other entry fires: no configuration key, skill, example or project setup changes.

## Verification

By hand, the scenarios of the QA plan with the checkout's own `tcw`.
