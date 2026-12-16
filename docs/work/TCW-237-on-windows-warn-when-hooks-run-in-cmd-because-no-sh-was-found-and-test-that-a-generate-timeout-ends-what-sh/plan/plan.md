# Plan — On Windows, warn when hooks run in cmd because no sh was found, and test that a generate timeout ends what sh started

## Steps

1. **Warning tests, red first.**
   - **Adds** to `tests/test_hooks_shell.py`:
     - `test_with_no_sh_a_warning_is_printed_once`: `sys.platform` is
       `win32` and `PATH` holds no `sh` and no `git`. Two `shell_args` calls
       give `(command, True)` each, and `capsys` standard error holds the
       warning exactly once.
     - `test_with_sh_nothing_is_printed`;
     - `test_off_windows_nothing_is_printed`.
   - **Changes** the `fresh_lookup` fixture to clear `_warn_no_sh`'s cache
     too.
   - **Done when:** the first test fails (nothing is printed today).
2. **The warning.**
   - **Changes** `tcw/work/hooks.py`: add `_warn_no_sh`, cached with
     `functools.lru_cache`, which prints the spec's line to `sys.stderr`.
     `shell_args` calls it when `_windows_sh()` is `None` on Windows.
   - **Done when:** step 1's tests pass. Removing the cache turns the
     "once" test red (mutation check, noted in the round).
3. **The Windows kill test.**
   - **Adds** `test_a_grandchild_started_through_sh_does_not_survive_the_timeout_on_windows`
     to `tests/test_generate_hook.py`, as spec Design 4. It is skipped off
     Windows, and when `hooks._windows_sh()` is `None`.
   - **Done when:** it passes, and goes red with the `taskkill` call in
     `_kill_group` removed (mutation check, noted in the round).
4. **The whole suite** on Windows has 0 failures.

## Documentation Sync

- `docs/guide/configuration.md` **[Guide-Topic-Change]**: where it says
  "(cmd only where there is none)", add that TCW then prints a warning.
- `skills/configure/references/work.md` **[Configuration-Key-Change]**: the
  same sentence, in the same place.
- `docs/development/use-cases.md` **[Project-Setup-Change]**: in S-12, the
  hooks requirement says a warning is printed when cmd runs them, and the
  `generate` timeout requirement names its Windows test.
- `docs/changelogs/upcoming/<folder>.md` **[Any-Code-Change]**: Added (the
  warning) and Internal (the test).
- `docs/release-notes/upcoming/<folder>.md` **[Public-API]**: on Windows
  with no `sh`, TCW now says so when it runs a hook in cmd.

## Verification

- By hand on Windows, with `PATH` set to `System32;Windows` (no Git): run
  `tcw work stage prompt` with a `generate` binding. The warning shows once,
  and the generate still runs through cmd.
