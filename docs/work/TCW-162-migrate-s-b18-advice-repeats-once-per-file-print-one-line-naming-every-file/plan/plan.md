# Plan — Say once, for all the files, which git rule would ignore them

One agent, on the branch `fix/lookup-messages`, which holds TCW-149, 162, 170, 172, 173, 187 and 257. The numbers after a step are the criteria it covers.

## Steps

1. **The grouping (1 to 4).** `tcw/migrate/plan.py`. `tests/migrate/test_migrate_ignored.py`: the tests that count on one line for each file, and new ones.
2. **The whole suite**, as CI runs it, with bare `pytest`.

New tests are also run against the code before the change, where they must fail.

## Documentation Sync

- `docs/changelogs/upcoming/TCW-162-migrate-s-b18-advice-repeats-once-per-file-print-one-line-naming-every-file.md` and `docs/release-notes/upcoming/TCW-162-migrate-s-b18-advice-repeats-once-per-file-print-one-line-naming-every-file.md`. It is a fix a user can see, so both files are written.
- `docs/upgrading/migration-guide-3.X-to-4.0.0.md`: B18 names one file or several.
- No other entry fires: no configuration key, skill or example changes.

## Verification

By hand, the scenarios of the QA plan with the checkout's own `tcw`.
