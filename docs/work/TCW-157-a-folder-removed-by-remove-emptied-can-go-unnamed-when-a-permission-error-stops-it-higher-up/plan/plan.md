# Plan — Name every empty folder that was removed, also when the next one cannot be

One agent, on the branch `fix/small-messages`, shared with TCW-138, 140, 141, 156, 157, 174 and 256.

## Steps

1. **The function** (criteria 1, 2). `tcw/object_folders.py`, `remove_emptied`. Tests in `tests/test_removal.py` for the function, a move and a removal, with the refusal imitated.
2. **The whole suite**, as CI runs it, with bare `pytest`.

The new tests are run against the code before the change too, and must fail there.

## Documentation Sync

- `docs/changelogs/upcoming/TCW-157-a-folder-removed-by-remove-emptied-can-go-unnamed-when-a-permission-error-stops-it-higher-up.md` and `docs/release-notes/upcoming/TCW-157-a-folder-removed-by-remove-emptied-can-go-unnamed-when-a-permission-error-stops-it-higher-up.md`.
- The guides: nothing a guide shows changes.
- No other entry fires: no configuration key, skill, example or project setup changes.

## Verification

By hand, the scenarios of the QA plan with the checkout's own `tcw`.
