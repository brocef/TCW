## Fixed

- `tcw migrate` writes a manifest entry for a project that only the run's own references name, where TCW 4, asked from the migrated project, would not find the folder the run read: the project is not near it, or another project's manifest places it elsewhere. `add_named` in `tcw/migrate/config.py` decides it, from the full identifiers the run writes (TCW-263).
