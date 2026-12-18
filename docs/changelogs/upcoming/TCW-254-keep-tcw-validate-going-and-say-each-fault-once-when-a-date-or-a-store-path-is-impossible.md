## Fixed

- A value PyYAML cannot build, such as the date `2026-13-45`, is a `yaml.constructor.ConstructorError` with its file and line (TCW-254). `yaml_source.load` turns the plain `ValueError` into one. Before, `tcw validate`, `tcw work list` and `tcw capabilities list` ended with only "month must be in 1..12, not 13".
- `tcw validate` no longer ends with a traceback for a store `path` that starts with a `~name` naming no user (`store_location`, `passed_over_stores`).
- `tcw validate` reports a taxonomy or capabilities `path` that names a file once, and no longer repeats a wrong `taxonomy.path` under `capabilities:`; a note says the capabilities were not checked.
- `tcw project new` passes on what is wrong with a declared repository that is already here, where it advised `tcw project provision`, which refuses it.

## Internal

- `yaml_source.safe_load` replaces `yaml.safe_load` outside `tcw/migrate`, and a guard in `tests/test_static_guards.py` keeps it so.
