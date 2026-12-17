# Plan — On Windows, remove a taxonomy term or capability whose folder holds a read-only file

Each step leaves the suite passing. The tests that need a real read-only
attribute run only on Windows (`sys.platform == "win32"`), and say so in
their skip reason.

## Steps

1. **Tests for the helper, red first.**
   - **Creates** `tests/test_removal.py`. It is Windows-only for the
     read-only cases; one portable case checks that the helper re-raises
     off Windows (with `sys.platform` patched to `linux`).
     - `test_remove_file_removes_a_read_only_file`
     - `test_remove_empty_folder_removes_a_read_only_folder`
     - `test_remove_tree_removes_read_only_files_and_folders`
     - `test_a_file_held_open_keeps_its_read_only_attribute`: the file is
       read-only and held open by `open()`, which shares no delete. The
       helper raises `PermissionError`, and afterwards
       `os.stat(f).st_mode & stat.S_IWRITE` is still 0.
     - `test_off_windows_the_error_is_raised_unchanged`
     - `test_a_link_is_never_made_writable`: a symbolic link to a read-only
       file, where links can be made; skipped when the system refuses links.
   - **Done when:** the file fails at import (`tcw.removal` does not exist).
2. **The helper.**
   - **Creates** `tcw/removal.py` with `retry_read_only`, `remove_file`,
     `remove_empty_folder` and `remove_tree`, as spec Design 1-4.
   - **Done when:** `tests/test_removal.py` passes on Windows.
3. **`_rm`, and the default store `init` replaces.**
   - **Changes** `tcw/store/fs.py`: `_rm` uses
     `remove_tree(path, on_error=errors.append)`, and the
     `if sys.version_info` branch goes. `init`'s
     `shutil.rmtree(default_root)` becomes `remove_tree(default_root)`.
   - **Adds** to `tests/test_partial_removal.py` a `read_only(folder)` helper
     that writes `resources/locked.txt` and marks it read-only, plus:
     - `test_rm_removes_a_read_only_file`, parametrized over `taxonomy rm`,
       `capabilities rm` and `capabilities reset`, using that file's
       existing setups. It asserts exit 0, a `removed` line for
       `locked.txt`, no folder left, and that `removal was partial` is
       absent from standard error.
     - `test_a_file_held_open_keeps_its_read_only_attribute` (CLI level):
       `taxonomy rm` of a term whose read-only file is held open. It is
       reported as partial, and the file stays read-only.
   - **Adds** `test_project_new_replaces_a_read_only_default_store`, in
     `tests/work/test_init_provision.py`, next to the existing pristine-store
     tests: the default store's `.gitkeep` is read-only, and `init` with
     another store path succeeds.
   - **Done when:** the new tests pass, and each goes red with the site
     reverted to `shutil.rmtree` (mutation checked and noted in the round).
4. **The other sites.**
   - **Changes:**
     - `tcw/convert_records.py:320`, `os.remove` → `remove_file`;
     - `tcw/migrate/execute.py:98-99`, `_delete` uses `remove_file`;
     - `tcw/object_folders.py` `remove_emptied`, `os.rmdir` →
       `remove_empty_folder`, keeping its `ENOTEMPTY`/`EEXIST` handling.
   - **Adds:**
     - `test_convert_removes_a_read_only_record`
       (`tests/test_convert_records.py`): a project in `state-file` layout
       whose term's `tcw-taxonomy.yaml` is read-only converts to
       `front-matter`, and the state file is gone;
     - `test_delete_removes_a_read_only_file` (`tests/migrate/`, against
       `execute._delete`);
     - `test_an_emptied_read_only_folder_is_removed` (`tests/test_removal.py`,
       against `remove_emptied`).
   - **Done when:** each passes, and goes red with its site reverted.
5. **`_remove_clone` on the shared helper.**
   - **Changes** `tcw/store/fs.py` `_remove_clone`: its `again` keeps
     `keep_going`, but calls `retry_read_only` for the retry.
   - **Done when:** the TCW-230 tests (`tests/test_fetch_project*.py`) pass
     unchanged.
6. **The whole suite** on Windows, with `pytest -n 10`, has 0 failures.

## Documentation Sync

- `docs/development/use-cases.md` **[Project-Setup-Change]**: in S-12,
  remove the gap "On Windows a read-only file cannot be deleted, …". Add the
  requirement from spec Use cases, and the gap "On Windows a record whose
  file is read-only cannot be changed … (TCW-239)".
- `docs/changelogs/upcoming/<folder>.md` **[Any-Code-Change]**: Fixed (the
  five sites) and Internal (`tcw/removal.py`).
- `docs/release-notes/upcoming/<folder>.md` **[Public-API]**: on Windows,
  removing a term or capability, converting records and migrating now
  delete read-only files, as on macOS and Linux.
- No guide, skill or configuration entry fires: no command, option or key
  changes, and the capability records already say a removal deletes the
  files.

## Verification

Hand checks that the tests do not cover:

- The spec's reproduction, run again with this branch's CLI: it exits 0
  with no folder left.
- Run on macOS by the reviewer: the full suite, for criterion 7.
