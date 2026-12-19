# Plan — Say what is mistyped in an identifier, and do not advise renaming a folder

One agent, on the branch `fix/small-messages`, shared with TCW-138, 140, 141, 156, 157, 174 and 256.

## Steps

1. **The words** (criteria 1, 2, 3). `tcw/ids.py`, `_typed_full_id`. Tests in `tests/test_ids.py`.
2. **The whole suite**, as CI runs it, with bare `pytest`.

The new tests are run against the code before the change too, and must fail there.

## Documentation Sync

- `docs/changelogs/upcoming/TCW-156-a-mistyped-project-or-component-part-in-an-address-is-told-to-rename-it-by-hand.md` and `docs/release-notes/upcoming/TCW-156-a-mistyped-project-or-component-part-in-an-address-is-told-to-rename-it-by-hand.md`.
- The guides: no guide shows these words.
- No other entry fires: no configuration key, skill, example or project setup changes.

## Verification

By hand, the scenarios of the QA plan with the checkout's own `tcw`.
