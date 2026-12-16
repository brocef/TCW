# Implement round 1

This work was done by hand on `fix/windows-sweep`, together with TCW-231
and TCW-234. All three came out of the same triage, because TCW's own code
is being changed (CLAUDE.md).

## What was done

1. **`shell_args`, `_windows_sh` and `_on_path`** in `tcw/work/hooks.py`
   (plan step 1).
   - `_on_path` walks only `PATH`'s absolute folders, so a relative entry
     such as `.` or an empty one never names the current folder.
   - `_windows_sh` takes the first `sh.exe` on `PATH`. Failing that, it
     looks beside the `git.exe` on `PATH`: `bin\sh.exe` or `usr\bin\sh.exe`,
     up to three folders up. It is cached.
   - `shell_args` returns `(command, True)` off Windows, or when no `sh` is
     found.
2. **Both callers** use it (plan step 2): `run_bindings`, and
   `generate._run`, whose `Popen` keeps `start_new_session=True`.
3. **Tests** (plan step 3), in `tests/test_hooks_shell.py`, 8 tests:
   - AC1 and AC2 run a real hook on Windows;
   - AC3, AC4 and AC5 patch `sys.platform` and `PATH`, so they run on
     every system.
   - A Windows-only test checks that the `sh` found on this machine is
     `sh.exe` and not in `System32`.
4. **The tests the triage named** (plan step 4). They are part of
   TCW-231's change:
   - commands are quoted for `sh` with `tests/shell_support.py`;
   - `evals/seed_fixture.py` quotes `sys.executable`;
   - Python programs in a hook name their files with `/`: under Git's
     `sh`, a `\\` reaches a native program as `\`.
5. **Documentation** (plan step 6):
   - `docs/guide/configuration.md` and `skills/configure/references/work.md`
     name the shell, and say to write a Windows path in a hook with `/`;
   - the changelog and release-note entries, the latter warning that a
     cmd-syntax hook must be rewritten;
   - S-12: the requirement and the known gap.

## Tests

- **Mutants**, each seen red, then restored:

  | Mutant                                       | Red                                                    |
  | -------------------------------------------- | ------------------------------------------------------ |
  | `shell_args` never returns the `sh` argv     | 4 of 8 (AC1, AC2, AC3 on Windows, AC4 beside Git)      |
  | `_on_path` accepts a relative `PATH` folder  | `test_ac4_the_current_folder_is_never_searched`        |

- The full suite is in TCW-231's round, which ran all three items together.

## Autonomous decisions

- **`sh` on `PATH` comes before the one beside Git.** The user's `PATH` is
  their choice, as `/bin/sh` is on POSIX. Git's `sh` is the fallback,
  because from PowerShell `PATH` holds only `Git\cmd`.
- **`shutil.which` is not used.** On Python 3.11 under Windows it searches
  the current folder first, and a project could plant an `sh.exe` there.
- **No advisor was consulted.** The spec's one choice, which shell to use,
  follows from the docs, whose examples are all POSIX, and from parity
  with macOS and Linux.
