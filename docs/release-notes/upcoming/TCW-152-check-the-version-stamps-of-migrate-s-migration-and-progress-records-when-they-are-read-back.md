## Fixes

- `tcw migrate` could lose the old capability ids kept in `.tcw/tcw-migration.yaml` when that file was damaged or written by a newer TCW. It now stops, changes nothing and says what to do.
- A migration that a newer TCW started is now left for that TCW to finish.
- Renaming a capability is refused while `.tcw/tcw-migration.yaml` cannot be read, because the old name would stay in it.
