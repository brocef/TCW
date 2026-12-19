## Fixed

- `tcw migrate` no longer writes over a migration record it cannot read, its own or one of a newer TCW, and names a related project's record it cannot read: the new blocker B21 (TCW-152, `RecordUnusable` in `tcw/migrate/record.py`). A key given twice, or a section of the wrong kind, counts as one it cannot read; any other value in the record is kept.
- `tcw migrate` does not follow a progress record a newer TCW wrote. B17 says to upgrade, and no longer to restore the project (`ProgressNewer` in `tcw/migrate/progress.py`).
- A rename or move of a capability is refused when the migration record, whose paths it rewrites, cannot be read; it used to leave the old path there.
