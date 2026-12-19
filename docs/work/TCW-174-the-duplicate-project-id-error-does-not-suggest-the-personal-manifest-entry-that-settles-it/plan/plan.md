# Plan — Say which manifest entry settles one project ID found in two folders

One agent, on the branch `fix/small-messages`, shared with TCW-138, 140, 141, 156, 157 and 256.

## Steps

1. **The words** (criteria 1, 2). `tcw/store/project.py`: `_duplicate`, used by `_visit` and `_checked`. `tests/test_manifest_cli.py`, where the test writes the entry the message names and runs the command again.
2. **The whole suite**, as CI runs it, with bare `pytest`.

The new test is run against the code before the change too, and must fail there.

## Documentation Sync

- `docs/changelogs/upcoming/TCW-174-the-duplicate-project-id-error-does-not-suggest-the-personal-manifest-entry-that-settles-it.md` and `docs/release-notes/upcoming/TCW-174-the-duplicate-project-id-error-does-not-suggest-the-personal-manifest-entry-that-settles-it.md`.
- The guides: none shows this error.
- No other entry fires: no configuration key, skill, example or project setup changes.

## Verification

By hand, the scenario of the QA plan with the checkout's own `tcw`.
