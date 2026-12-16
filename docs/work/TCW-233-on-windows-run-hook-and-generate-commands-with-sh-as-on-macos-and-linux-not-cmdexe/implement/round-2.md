# Implement round 2

This round answers review round 1, which was rejected. It was done by hand
on `fix/windows-sweep`, on top of 3124a8b6.

## Findings

1. **The climb from `git.exe` could reach a folder any user may write to.**
   - `_windows_sh` now asks `_git_install` (`tcw/work/hooks.py`). It
     returns a folder only when that folder holds the `git.exe` found in
     one of the places Git for Windows keeps its own: `cmd\`, `bin\` or
     `mingw64\bin\`. The folder must also hold `cmd\git.exe` and an
     `sh.exe` (`bin\` or `usr\bin\`).
   - A `git.exe` anywhere else names no install, so hooks fall back to cmd
     as before. That covers `C:\tools\git.exe`, a package manager's shim,
     and a folder that is merely named `bin`.
   - New tests in `tests/test_hooks_shell.py`:
     - `test_ac4_a_git_outside_a_git_install_names_no_sh`, for
       `C:\tools` and a chocolatey-style shim, with `sh.exe` planted
       where the old climb reached;
     - `test_ac4_a_folder_named_bin_is_not_an_install_without_cmd_git`;
     - `test_ac4_every_git_of_an_install_leads_to_its_sh`, for `cmd`,
       `bin` and `mingw64/bin`.
   - Mutation check: with the marker test removed, the shim and the
     `bin` cases go red.
2. **`skills/configure/references/work.md` lacked two sentences.** It now
   says what `docs/guide/configuration.md` says:
   - under that `sh` on Windows, `$PWD` reads `/c/…` or `C:/…` while the
     `TCW_*` variables hold `C:\…`, and each form works;
   - a Windows path in a hook is written with `/`, since a `\\` reaches a
     program as `\`.

   The guide now says "`/c/…` or `C:/…`" too. Round 1 had only `/c/…`, but
   a `tcw` started from Git Bash passes `C:/…`, as the Windows reviewer
   saw by hand. The guide's line is rewrapped.

## Low findings folded in

- `_windows_sh`'s docstring says the lookup is once per process, so a
  `tcw serve` started before Git was installed runs hooks in cmd until it
  is restarted.
- `_on_path` reads a `PATH` entry written in quotes without them
  (`test_a_path_entry_in_quotes_is_searched`).

## Not done here

The review lists these as needing a separate change:
- a Windows test that a `generate` timeout kills what `sh` started;
- a warning when hooks fall back to cmd.

## Tests

- `tests/test_hooks_shell.py`: 15 passed.
- Hand check, from a `PATH` of only `Git\cmd` and `System32`:
  `_windows_sh()` returns `C:\Program Files\Git\bin\sh.exe`.
- Full suite (`.venv-pip`, `pytest -n 10`): `9937 passed, 196 skipped`, 0
  failed. This run covers TCW-231, TCW-233 and TCW-234 round 2 together.

## Autonomous decisions

- **The install is recognised by the layout around the `git.exe` found.**
  The other option was asking `git --exec-path`, which would also follow a
  shim. But that costs a process at every lookup and trusts whatever
  program is on `PATH` under the name `git`. A shim user has Git's own
  `cmd\` on `PATH` too, as the installer puts it there. No advisor was
  consulted: the review's suggested fix settles it.
