# Implement round 1

This work was done by hand on `fix/windows-442`, with TCW-235, TCW-237 and
TCW-238 (CLAUDE.md: TCW's own code is being changed).

## What was done

1. **`tests/test_removal.py`**, written first. It went red at import, since
   `tcw.removal` did not exist.
2. **`tcw/removal.py`**: `retry_read_only`, `remove_file`,
   `remove_empty_folder` and `remove_tree(path, on_error=None)`, as spec
   Design.
3. **`_rm`** (`tcw/store/fs.py`) uses `remove_tree(path,
   on_error=errors.append)`, which replaces its own branch on the Python
   version. `init`'s `shutil.rmtree(default_root)` became `remove_tree`.
   - Tests: `test_rm_removes_a_read_only_file`, parametrized over
     `taxonomy rm`, `capabilities rm` and `capabilities reset`;
     `test_a_file_held_open_keeps_its_read_only_attribute` in
     `tests/test_partial_removal.py`; and
     `test_init_moves_an_empty_store_whose_gitkeep_is_read_only` in
     `tests/work/test_init_provision.py`.
4. **The other delete sites:**
   - `convert_records.py` uses `remove_file`;
   - `remove_emptied` uses `remove_empty_folder`;
   - migrate's `_delete` keeps `path.unlink()` and calls `retry_read_only`
     only when that is refused (see below).
   - Tests: `test_convert_removes_a_read_only_state_file`,
     `test_delete_removes_a_read_only_file` and
     `test_an_emptied_read_only_folder_is_removed`.
5. **`_remove_clone`** now uses `remove_tree`, with an `on_error` that
   raises unless `keep_going`. The TCW-230 tests in
   `tests/test_fetch_project*.py` pass.
6. **The project's static guards:**
   - `tests/test_ownership_sweep.py` counts any call named `remove` as a
     possible store write. It now lists `removal.py:remove_file` as "not a
     store" (`os` is the module).
   - It drops `convert_records.py:apply`. Apply was listed only because its
     `os.remove` matched that name, and the guard refuses a listed caller it
     no longer finds.
7. **Documentation**:
   - S-12 gains a requirement; the gap is replaced by TCW-239's;
   - changelog: Fixed and Internal;
   - release note: Fixes.

**Mutation checks.** Each was reverted after it went red.

| Mutation | What went red, and why |
| --- | --- |
| `_rm` on bare `shutil.rmtree` | The three `test_rm_removes_a_read_only_file` cases, with "the removal was partial: … locked.txt (Access is denied)" |
| `init` on `shutil.rmtree` | The init test, with `[WinError 5] Access is denied: …\.gitkeep` |
| `convert_records` on `os.remove` | The convert test: exit 1, after writing `description.md` |
| `_delete` re-raising | The migrate test, with `PermissionError` |
| `remove_emptied` on `os.rmdir` | The emptied-folder test, with `PermissionError` |
| `_remove_clone` on `shutil.rmtree(ignore_errors=keep_going)` | Three `test_fetch_project` tests and the cleanup test |

**By hand.** I ran the spec's reproduction with this branch's `tcw`, after
`Set-ItemProperty … IsReadOnly $true` (checked: `True`). It printed
`removed` for all three files, `resources/locked.txt` included, exited 0,
and left `docs/taxonomy/` empty.

## Tests

Run just now, on Windows 11, at 068af96e:
`pytest -n 10 -q -p no:cacheprovider` gave **10006 passed, 196 skipped, 0
failed**. `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

The run before that, in a fresh clone set up as TCW-238's note says, had
three failures:

- **Two were real, and are fixed in step 6 here and in TCW-237:**
  `test_ownership_sweep` and `test_static_guards`.
- **The third was a race in `tests/serve/test_security.py`**, which this
  branch does not touch. It passes on its own. It is filed as TCW-241.

## What the plan or spec got wrong

- **`remove_file` calls `os.remove`, not `os.unlink`.** The plan named
  neither, but the first version used `os.unlink`. That broke
  `test_every_stop_is_finished_by_running_again`. That test's stop harness
  (`tests/move_stops.py`) counts `os.remove` and `Path.unlink` as writes, but
  not `os.unlink`, so a delete it did not count looked unexplained.
  - `retry_read_only` looks up the delete functions when it is called, not
    when the module loads. A wrapped `os.remove` is then still recognized.
- **migrate's `_delete` keeps `path.unlink()`.** The plan had it call
  `remove_file`. Three tests in `tests/migrate/test_migrate_f_single.py`
  find the migration's delete by its kind, `Path.unlink`, and stopped
  finding it (`StopIteration`). Now `Path.unlink` runs first, and the retry
  runs only when it is refused.
- **The guards in step 6 were not in the plan.** I found them in the full
  run.
- **The spec's `test_remove_tree_…` on_error test** expected only
  `PermissionError`s. A held file also leaves its folder non-empty, so
  `rmtree` reports `OSError(41, 'The directory is not empty')` for the
  folder too. The test asserts the first error, the file's.

## Records changed

None: `capabilities.yaml` is empty (`new: []`, `changed: []`,
`removed: []`).

## Rejections answered

None: this is round 1.

## Autonomous decisions

- **Keep `_delete` on `Path.unlink`** rather than changing the tests that
  find it by that name. Those tests pin what the stop harness observes; the
  fix had no reason to change it. No advisor consulted: the code settles it.
- **Drop the `convert_records.py:apply` entry** from the writer list, rather
  than keep a call that matches only by name. The guard requires the list
  to match the calls it finds, and apply calls no store writer.
