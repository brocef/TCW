# Plan — run hook and generate commands with sh on Windows

1. **`shell_args` and `_windows_sh`** in `tcw/work/hooks.py`.
   - `_windows_sh` walks `PATH`'s folders itself, never the current folder:
     first for `sh.exe`, then for a `git.exe`, from which it climbs up to
     three folders, looking for `bin\sh.exe` or `usr\bin\sh.exe`.
   - It is cached.
   - It skips any match named `bash`. (Its name is `sh.exe`, so this is
     already true; a test pins it.)
2. **Use it** in `run_hooks` and in `generate._run`.
   - The `Popen` keeps `start_new_session=True`.
   - The kill path is unchanged.
3. **Tests**, in `tests/test_hooks_shell.py`:
   - AC1 and AC2 on Windows, through `tcw work advance --dry-run`;
   - AC3 with `sys.platform` patched;
   - AC4 with a planted `sh.exe` in `tmp_path` as the current folder, and
     with `PATH` holding only a folder with `git.exe` beside `..\bin\sh.exe`;
   - AC5 with an empty `PATH`.
4. **The 23 tests the triage named**, with their fixtures:
   - `sh_path` from `tests/shell_support.py`;
   - `$(pwd -W 2>/dev/null || pwd)` for `$PWD`;
   - `cd … && pwd -P` for `TCW_ITEM_PATH`;
   - the skip of `test_a_grandchild_does_not_survive_the_timeout` on
     Windows, because `os.kill(pid, 0)` ends a process there;
   - also `evals/seed_fixture.py:583` and `tests/work/test_cli_config.py:160`.
5. **Full suite on Windows**: no test fails that passed before.
6. **Documentation:**
   - `docs/guide/configuration.md`, and the hooks and `generate` sections
     of `skills/configure/references/work.md`, name the shell;
   - the changelog and release-note entries under `upcoming/`, with the
     warning about cmd-syntax hooks;
   - S-12's new requirement and known gap.
