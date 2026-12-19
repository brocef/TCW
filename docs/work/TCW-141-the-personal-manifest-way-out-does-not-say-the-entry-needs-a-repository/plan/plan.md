# Plan — Say that an entry that places a clone elsewhere needs a repository

One agent, on the branch `fix/small-messages`, shared with TCW-138, 140, 141, 156, 157, 174 and 256.

## Steps

1. **The words** (criteria 1, 2). `tcw/provision.py`, `_way_out`. A test for each form in `tests/test_project_provision.py`.
2. **The whole suite**, as CI runs it, with bare `pytest`.

The new tests are run against the code before the change too, and must fail there.

## Documentation Sync

- `docs/changelogs/upcoming/TCW-141-the-personal-manifest-way-out-does-not-say-the-entry-needs-a-repository.md` and `docs/release-notes/upcoming/TCW-141-the-personal-manifest-way-out-does-not-say-the-entry-needs-a-repository.md`.
- The guides: the guide already says that the entry needs both.
- No other entry fires: no configuration key, skill, example or project setup changes.

## Verification

By hand, the scenarios of the QA plan with the checkout's own `tcw`.
