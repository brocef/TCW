# Plan — Keep tcw validate going, and say each fault once, when a date or a store path is impossible

One agent, on the branch `fix/broken-neighbour`, after TCW-252's code. The tests pass after each step.

## Steps

1. **One way to read YAML** (D1; criteria 1 to 4).
   - `tcw/store/yaml_source.py`: `load` keeps the place of the innermost value whose building raised a plain `ValueError`, and raises `ConstructorError` with the reason and that place. Add `safe_load(text, path=None)`, which is `load` with `SafeLoader` and, with no path, no file name.
   - Use it for each `yaml.safe_load` in `tcw/config_cli.py`, `tcw/convert_records.py`, `tcw/object_folders.py`, `tcw/provision.py`, `tcw/rewrite.py`, `tcw/store/config_edit.py`, `tcw/store/fs.py`, `tcw/store/project.py`, `tcw/validate.py`, `tcw/work/fs_backend.py`, `tcw/work/gates.py`, `tcw/work/jira/backend.py` and `tcw/work/layout.py`, giving the path where there is one. `read_override` in `tcw/config_keys.py` uses `load`.
   - Where the caller puts the file's name before the error, a message must not name it twice: those callers give no path.
   - Create `tests/test_yaml_source.py` (the error's type, line and reason; a nested value; a duplicate key and a syntax error unchanged) and `tests/test_impossible_values.py` (criteria 1 to 4 through the command line, each beside a second fault that must still be reported).
   - Done when those pass, having failed before.
2. **The guard** (criterion 9). `tests/test_static_guards.py`: no call of `yaml.safe_load` outside `tcw/migrate` and `yaml_source.py`. Done when it passes, and fails with one call put back.
3. **An unknown user in a store's path** (D2; criterion 5). `tcw/store/fs.py`: `store_location` and `passed_over_stores`. Test in `tests/test_validate.py`.
4. **Each fault once** (D3, D4; criteria 6 and 7). `tcw/validate.py`: the component checks and `_run_check`. Tests in `tests/test_validate.py`, for both stores, also where a repository is declared beside the bad path, which must still be reported.
5. **The advice of `tcw project new`** (D5; criterion 8). `init` in `tcw/store/fs.py`. Test in `tests/test_store_provisioning.py`.
6. **The record.** `docs/capabilities/cli/validate-a-project/description.md`, by the `capabilities-create` procedure.
7. **The whole suite**, as CI runs it, with bare `pytest`.

## Documentation Sync

- `docs/changelogs/upcoming/TCW-254-keep-tcw-validate-going-and-say-each-fault-once-when-a-date-or-a-store-path-is-impossible.md` and `docs/release-notes/upcoming/TCW-254-keep-tcw-validate-going-and-say-each-fault-once-when-a-date-or-a-store-path-is-impossible.md`: every step (code and command line change).
- `docs/guide/linking-and-validation.md`, if it describes what malformed YAML does: an impossible date is treated the same.
- No other entry fires: no configuration key, skill, example or project setup changes.

## Verification

By hand, the five scenarios of the QA plan with the checkout's own `tcw`.
