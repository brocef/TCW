# Implement round 2

This round answers review round 1, which was rejected. The work was done by
hand on `fix/windows-sweep`, and the ticket was moved back to In Progress.

## What was done

1. **AC7: the four tests** (finding 1).
   - `tcw/work/record.py`'s `readable` returns the unreadable items with
     `/`.
   - `tcw/rewrite.py:541` (`cannot be read`) uses `path_text`.
   - `tests/test_rewrite.py` expects `/` in `spec.md`'s three mention lines.
2. **The other messages** (finding 2). These now use `/`:
   - `tcw/store/project.py`:
     - `no folder next to …`;
     - all of `_search_conflict`;
     - the `(overridden on this machine by …)` file.
   - `tcw/provision.py`: the `places it at` folder (two messages), and
     `_file`, which names a placement's manifest in three messages.
   - `tcw/work/advance.py`: the round in `_round_hint`.
   - `tcw/config.py`: `user_config_label()`, the user-wide file as messages
     name it.
   - Three more that the TCW-231 triage found:
     - the retired `connected-projects` key's file (`tcw/store/fs.py:381`);
     - a comment that cannot be read (`tcw/work/fs_backend.py:579`);
     - the folder in `tcw work edit --blocks`' advice (`tcw/work/cli.py`).
       It is converted before it is quoted, so a folder with a space
       stays one argument.

   The test expectations these broke compare with `.as_posix()`. They are
   in `test_manifest_cli`, `test_personal_allowlist`,
   `test_personal_identity`, `test_parent_links` and `test_project_provision`.
3. **Ids are values** (finding 3). A capability's id or a taxonomy path
   (`cli/x`) is an identifier, not a file path. Every `path_text` that
   round 1 put around one was removed:
   - all of `tcw/work/gates.py`, which is now exactly as before TCW-229;
   - every `id_path` field, in `tcw/store/base.py`, `tcw/store/fs.py`,
     `tcw/migrate/overrides.py`, `tcw/serve/records.py` and
     `tcw/capabilities/cli.py` and `tcw/taxonomy/cli.py`.

   `gates.py:361` again strips a label that was formatted the same way.
4. **The Jira request URL** (finding 4). `tcw/work/jira/client.py` sends
   `f"{site}{path}"` again.
5. **The strip handlers are pinned** (finding 5).
   - `test_a_declared_store_whose_configured_path_is_a_file_names_the_file_once`
     (`tests/test_store_provisioning.py`) goes red when
     `tcw/store/fs.py`'s handler accepts only the native spelling:
     `C:/…/tcw-config.yaml` then appears twice.
   - `test_a_config_error_loses_the_file_name_its_finding_gives`
     (`tests/test_path_text.py`) goes red when `_config_message` does.
6. **Values that are not paths** (finding 6). `path_text` was removed from:
   - the count and noun in `tcw/migrate/report.py`;
   - stage names in `tcw/work/advance.py`;
   - slugs in `tcw/work/resolve.py`'s advice and in the Jira backend;
   - the `ValueError` in `tcw/validate.py:745`;
   - the documentation entries' paths in `render_documentation`;
   - a store's configured `path` (`store at …`) and the capability folder
     "made at …, the path as given".

   The config-value sites the review listed that were left (`checkout`) name
   a folder TCW resolved, not the value as written.
7. **Nits.**
   - The unused imports in `tcw/ids.py`, `tcw/serve/work.py` and
     `tcw/work/jira/remote.py` are gone.
   - The release note's heading is `## Fixes`.
   - `tests/test_store_provisioning.py` no longer wraps command words in
     `Path`.

## Tests

- **Mutants**, each seen red, then restored:

  | Mutant                                                  | Red                                                                                 |
  | ------------------------------------------------------- | ----------------------------------------------------------------------------------- |
  | `fs.py`'s strip accepts only `f"{config_path}: "`       | `test_a_declared_store_whose_configured_path_is_a_file_names_the_file_once`         |
  | `validate._config_message` accepts only the native form | `test_a_config_error_loses_the_file_name_its_finding_gives`                         |
  | no strip in `fs.py` at all                              | the same test, which no other test caught (the full provisioning files: no failure) |

- **The four AC7 tests** now pass:
  - `test_show_with_another_item_unreadable`
  - `test_unreadable_records_are_named`
  - `test_ac19_an_unreadable_capabilities_yaml_stops_a_rename`
  - `test_by_field_not_by_value_the_rest_are_mentions`
- **The full suite on Windows**, with `pytest -n 10`, against round 1's run
  (`250 failed`):
  - the first run gave `247 failed, 9667 passed, 178 skipped`. It fixed 11
    tests and broke 8, all expectations of the messages this round
    converted, which were then updated;
  - the final run gave `238 failed, 9676 passed, 178 skipped`. One test
    failed that passed in round 1:
    `test_an_id_the_naming_project_names_and_nothing_holds_is_not_here`,
    whose expected text held `\`. It now compares with `.as_posix()`, and
    passes;
  - the 238 are TCW-231's, which TCW-233 and TCW-234 also cover;
  - `test_static_guards`, `test_subprocess_stdin`,
    `test_documentation_layout` and `test_path_text`: 135 passed.
- **Other checks:** `tcw validate` reports 0/0/0, and Prettier passes.

## Autonomous decisions

- **Revert `gates.py` rather than accept both spellings there.** The
  review suggested making the label strip tolerant. Reading the code
  showed that the "path" formatted there is a capability id, a value, so
  round 1 should never have converted it. Reverting removes the mismatch at
  its source, and keeps ids identical on every platform. The same applied
  to every `id_path` field.
- **No advisor was consulted** this round: every finding was a defect with
  one fix that the code settles.
