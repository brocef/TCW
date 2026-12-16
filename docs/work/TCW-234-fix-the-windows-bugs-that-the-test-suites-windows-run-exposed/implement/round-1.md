# Implement round 1

This work was done by hand on `fix/windows-sweep`, with TCW-231 and TCW-233
(CLAUDE.md: TCW's own code is being changed).

## What was done

All eight goals, as the triage verified them (plan step 1):

1. **`tcw/store/fs.py` `init`** writes `location.as_posix()`.
2. **`tcw/config.py` `store_location_problem`** refuses `~…`, `/…`, `\…`,
   or any value with a drive.
3. **`tcw/object_folders.py` `walk`**: a link whose `is_dir()` raises
   `OSError` is passed over.
4. **`tcw/store/project.py` `_insteadof_rules_of_user`** uses `HOME` when
   it is set.
5. **`tcw/migrate/execute.py` `_write_back`**: `list2cmdline` on Windows,
   `shlex.join` elsewhere.
6. **`tcw/cli.py` `_reader_gone`** is used where `BrokenPipeError` was
   caught. Off Windows it is `isinstance(error, BrokenPipeError)`.
7. **`tcw/serve/server.py`**: `allow_reuse_address = sys.platform != "win32"`.
8. **The scripts:**
   - `scripts/cut_version.py`: `relative_to(root).as_posix()`;
   - `scripts/check_versions.sh`: a deadline of `SECONDS + 3`;
   - the migration guide: `cd … && pwd -P`.

Two sites in the triage patch had already been converted by TCW-229 round
2 (`fs.py:381`, `fs_backend.py:579`), so they were not applied again.

## Tests

- **AC2** has a new test file, `tests/test_store_location_portability.py`
  (10 cases), which runs on every system. Mutant: the old condition (`~`,
  or `is_absolute()`) turns `/tmp/x`, `\x` and `c:x` red on Windows.
- The other goals are pinned by the tests that failed on Windows before
  and pass now. The triage saw each one red, and the full suite shows each
  one green:
  - AC1: `test_config_edit_writers` ×2 and `init_scaffolds` ×2;
  - AC3: `test_store_bounds` `…symlinked_entry` ×2;
  - AC4: `test_worktree_remote_forms` `insteadof…[home]`;
  - AC5: `test_stale_progress_advice`'s write-back tests;
  - AC6: `test_cli_handler` ×3;
  - AC7: `test_process`'s port-in-use test;
  - AC8: `test_cut_version`, `test_check_versions` and
    `test_migration_guide`.
- **Off Windows**, AC5's advice text is `shlex.join(argv)`. That equals
  the old `shlex.quote(exe) -c shlex.quote(program)`, and
  `test_stale_progress_advice` compares it.
- The full suite is in TCW-231's round.

## Autonomous decisions

- **AC2 also refuses `\x` and `C:/x` on macOS and Linux.** A shared file is
  read on every system, so a value absolute on any system is not portable.
  No advisor was consulted: the existing check's purpose, as its docstring
  states it, settles it.
- **PowerShell quoting of the write-back advice** is left as a known gap
  (S-12). cmd quoting runs in PowerShell after `&`.
