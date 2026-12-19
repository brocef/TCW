# Plan — Check the version stamps of migrate's records when they are read back

One agent, on one branch with TCW-153. The numbers after a step are the spec's criteria it covers.

## Steps

1. **Reading the migration record (1 to 4).** `tcw/migrate/record.py`: `read_record` gives the mapping or raises `RecordUnusable` with the reason; `plan_record` lets it through only when there is something to add. `tcw/migrate/plan.py` makes it B21; `tcw/migrate/model.py` names the range of codes. Tests in a new `tests/migrate/test_migrate_record_versions.py`.
2. **A related project's record (5).** `tcw/migrate/overrides.py` and `tcw/migrate/stores.py`, the blocker kept on the family as B5 is. Test in the same file.
3. **The progress record (6, 7).** `tcw/migrate/progress.py`: the version is checked before the shape; `tcw/migrate/cli.py`: the advice for a newer one. Tests in the same file.
4. **A rename (8).** `tcw/rewrite.py`, `tcw/move.py`: the record is checked for a change of a capability. Test in the same file.

Each new test is also run against the code before the change, where it must fail.

## Documentation Sync

- `docs/changelogs/upcoming/TCW-152-check-the-version-stamps-of-migrate-s-migration-and-progress-records-when-they-are-read-back.md` and `docs/release-notes/upcoming/TCW-152-check-the-version-stamps-of-migrate-s-migration-and-progress-records-when-they-are-read-back.md`: a user sees the change.
- `docs/upgrading/migration-guide-3.X-to-4.0.0.md`: B21 beside the other blockers, and the sentence about re-running with a progress record.

## Verification

By hand, the scenarios of the QA plan with the checkout's own `tcw`.
