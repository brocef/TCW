# Plan — Say why a manifest may not place a clone where it does

One agent, on the branch `fix/small-messages`, shared with TCW-138, 140, 141, 156, 157, 174 and 256.

## Steps

1. **The words** (criteria 1, 2, 3). `tcw/provision.py`, `_bound_problem`. Tests in `tests/test_project_provision.py` and `tests/test_fetch_project.py`.
2. **The guide** (criterion 4). `docs/guide/multi-repo.md`.
3. **The whole suite**, as CI runs it, with bare `pytest`.

The new tests are run against the code before the change too, and must fail there.

## Documentation Sync

- `docs/changelogs/upcoming/TCW-140-the-placement-bound-s-refusal-says-outside-folder-for-a-hidden-folder-or-one-nested-inside-it.md` and `docs/release-notes/upcoming/TCW-140-the-placement-bound-s-refusal-says-outside-folder-for-a-hidden-folder-or-one-nested-inside-it.md`.
- The guides: `docs/guide/multi-repo.md` shows the refusal and says that one word covers every case.
- No other entry fires: no configuration key, skill, example or project setup changes.

## Verification

By hand, the scenarios of the QA plan with the checkout's own `tcw`.
