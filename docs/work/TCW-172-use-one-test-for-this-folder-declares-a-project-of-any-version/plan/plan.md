# Plan — One test for whether a folder declares a TCW project

One agent, on the branch `fix/lookup-messages`, which holds TCW-149, 162, 170, 172, 173, 187 and 257. The numbers after a step are the criteria it covers.

## Steps

1. **The function (1 to 3).** `tcw/project_files.py`, `tcw/store/project.py`, `tcw/migrate/legacy.py`, `tcw/migrate/config.py`, `tcw/migrate/family.py`. A table test in `tests/test_project_files.py`.
2. **The whole suite**, as CI runs it, with bare `pytest`.

New tests are also run against the code before the change, where they must fail.

## Documentation Sync

- `docs/changelogs/upcoming/TCW-172-use-one-test-for-this-folder-declares-a-project-of-any-version.md`. Nothing a user sees changes, so only the changelog is written.
- No guide: nothing a user sees changes.
- No other entry fires: no configuration key, skill or example changes.

## Verification

By hand, the scenarios of the QA plan with the checkout's own `tcw`.
