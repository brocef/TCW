# Implement round 2

This round answers review round 1, which was rejected. It was done by hand
on `fix/windows-sweep`, on top of 3124a8b6.

## Findings

1. **`test_advance.py:352` was weaker on macOS and Linux.** The exact
   `test "$TCW_ITEM_PATH" = "$TCW_PROJECT_ROOT/work/1-thing"` is back off
   Windows. On Windows only, the two are compared as folders, since there
   `TCW_ITEM_PATH` holds `\`.
2. **The `test_store_bounds` links.** Answered with TCW-234 finding 4:
   `test_a_link_that_cannot_be_followed_does_not_stop_the_listing` makes a
   link whose target is written with `/`, and goes red on Windows without
   the walk fix. `_plant` keeps native separators, because the tests that
   use it check writes through a link, which needs a link Windows can
   follow.
3. **`tests/shell_support.py:30`.** The docstring is raw. Every `.py`
   under `tests/`, `tcw/`, `scripts/` and `evals/` compiles under
   `python -W error`.

## Low findings folded in

- `test_unpushed_version_script::test_script_is_executable` checks
  `os.access(SCRIPT, os.X_OK)` again off Windows.
- **Scripts run by their shebang off Windows, as before.**
  `script_command` in `tests/_gitbash.py` returns `[script, *args]` off
  Windows and `[BASH, script, *args]` on it. `BASH_ON_PATH` is the `bash`
  on `PATH` off Windows, and `BASH` on it. Both are used in
  `test_remote_session_setup`, `test_session_bootstrap`,
  `test_unpushed_version_script` and `test_migration_guide`. So a Mac with
  Homebrew's bash first runs these tests with it, as it did.
- `_posix_sh()` is removed from `test_stale_progress_advice.py`.
- `test_migration_guide_4_0._grep_matches` uses a `TemporaryDirectory`.
- **A correction to round 1.** Its "What was done" says each change is
  `.as_posix()`, a helper or a skip. That is not all of them. Some `sh`
  hooks became Python one-liners run through `python_command`:
  - `test_cli_contract::test_hooks`;
  - `test_require_artifact`;
  - `test_run_in_folder`;
  - `test_project_files_cli`'s `CONFIG_DIR`, used also by
    `test_manifest_worktree`.

  What they check is unchanged. The one thing lost on macOS is
  `test_hooks`' check of shell variable expansion; that is still checked
  by `tests/work/test_advance.py`'s hook tests, which keep their `sh`
  text.

## Not done here

`CONTRIBUTING.md`'s note on running the suite on Windows is left to a
separate change, as the review says.

## Tests

- Full suite (`.venv-pip`, `pytest -n 10`): `9937 passed, 196 skipped`, 0
  failed. That is 17 more passes than round 1, from the new tests of
  TCW-233 and TCW-234.
- The touched script tests on Windows: 889 passed.

## Autonomous decisions

- **Shebang off Windows, `BASH` on it.** Both reviews named this; it
  restores the exact behaviour off Windows. No advisor was needed.
