## Fixed

- `tcw migrate` writes a manifest entry for a project that only the run's own references name, where TCW 4, asked from the migrated project, would not find the folder the run read: the project is not near it, another project's manifest places it elsewhere, or a manifest and TCW 4's search disagree. Such an entry never stops the run. `add_named` in `tcw/migrate/config.py` decides it, from the full identifiers the run writes (TCW-263).
- Run in a linked git worktree that lies deeper or less deep than its main checkout, `tcw migrate` writes the `path` of a manifest entry it derives from a folder so that it leads to the project from the main checkout, where TCW 4 reads it from. It was relative to the worktree, and led elsewhere (TCW-263).
