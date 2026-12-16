# Implement round 3

This round answers review round 2, which was rejected. It was done by hand
on `fix/windows-sweep`, after TCW-231, TCW-233 and TCW-234's commits.

## What was done

1. **The two messages** (finding 1).
   - Both `StoreDeclarationError`s in `tcw/store/fs.py` that name the
     configuration file now use `path_text`: the removed-`extends` message,
     and the line above it.
   - `tcw/cli.py`'s override line is left as it is, on purpose. Its
     `locator` is the value of a `TCW_PROJECT_*` variable as the user set
     it, and `ProjectOverride.locator` is opaque above the store
     (`tcw/store/base.py`). A value the user wrote is shown as written, as
     the spec's non-goal says.
2. **The tests that failed the other way** (finding 2). They now pass:
   - `test_project_info` ac13;
   - `test_project_files_cli` ac13 and ac13a;
   - `test_project_provision` ac19, ac24 ×2, ac32 and ac35.

   Their expectations became `.as_posix()` in TCW-231's commit, which also
   fixed what kept them failing before this item. Round 2's statement that
   all 238 failures were TCW-231's was wrong, and is withdrawn.
3. **Ids, slugs, URLs and values as written** (findings 3 and 4). These no
   longer go through `path_text`:
   - **capability and term ids:**
     - `tcw/store/fs.py`: `_no_such`, `add`'s three refusals and its
       `capabilities set` command, `reset`'s refusal, and the
       letter-case refusal;
     - `tcw/object_folders.py`'s `parent:` advice;
     - `tcw/taxonomy/cli.py`;
     - `tcw/migrate/overrides.py`, three sites;
     - `tcw/migrate/legacy.py`, four sites;
     - `tcw/migrate/config.py`, the five `projects.children`/extends
       messages;
   - **slugs:** `tcw/work/backend.py` and `tcw/work/model.py`;
   - **URL paths:** `tcw/serve/server.py`, and every message in
     `tcw/work/jira/client.py`;
   - **values as the user wrote them:**
     - `repository.checkout`, in `tcw/store/checkouts.py` and
       `tcw/migrate/legacy.py`;
     - the A14 locator in `tcw/migrate/config.py`;
     - the `tcw -C` argument in `tcw/cli.py`'s six refusals;
     - the documentation entries' paths in `tcw work docs`;
   - **the command "as typed":** `tcw/move.py` and `tcw/work/cli.py`.

   Eight files that no longer use it lose the import. Seven of them are
   now as they were before this item.

   `tests/migrate/test_migrate_manifests.py`'s A14 expectation is native
   again, since it quotes the value written in the YAML.
4. **The order nit** (finding 5) is gone with item 3: neither "as typed"
   command converts anything.

## Tests

- The files these edits touch, and the review's tests: `pytest -n 10` over
  `tests/migrate`, `tests/serve`, `tests/work`, `test_run_in_folder`,
  `test_capabilities`, `test_object_folders`, `test_project_info`,
  `test_project_files_cli`, `test_project_provision`,
  `test_store_provisioning`, `test_tree_move`, `test_path_text`,
  `test_static_guards` and `test_subprocess_stdin`.
  - First run: 6 failed, all A14's expectation.
  - After the fix, `test_migrate_manifests`: 24 passed.
- **Full suite** (`.venv-pip`, `pytest -n 10`): `8 failed, 9912 passed, 196 skipped`.
  - Seven were tests pinning the old form of round 3's own changes:
    - `test_capabilities_federation` and `test_taxonomy` (five cases)
      expected the removed-`extends` message with a native path, and now
      expect `/`;
    - `test_tree_store_raises::test_the_check_sees_a_value_error` replaces
      the `no such capability` line by its text, and is back to its
      state before this item.
  - The eighth, `serve/test_security`'s no-`Content-Length` write, is
    the known load flake (`WinError 10053`); it passes when run alone.
  - Those four files then gave 165 passed.

## Autonomous decisions

- **The override line stays native.** It quotes a value the user set, and
  the store interface calls the locator opaque. The spec's non-goal covers
  it. No advisor was consulted: the code's own contract settles it.
- **A `tcw -C` argument is shown as typed.** The spec's non-goal covers a
  value the user wrote. Round 1 had converted it.
